"""Plan-2 step 206 (Lane 2): optimisation-solver family
differential fuzz -- no new builtin; fzero/fminbnd/fminsearch/
fsolve/optimset are core builtins in mr.py (_optimset_builtin
28637, _solver_options 28820, _fzero_builtin 28883,
_fzero_out 29017, _fsolve_builtin 29034, _objective 29192,
_fminsearch_builtin 29278, _fminbnd_builtin 29322) and the
extension loader raises on a name collision for ext_fuzz*
modules, so an ext module cannot override them.  This module
registers nothing; it records the defect classes for the
coordinator (Lane 1 owns mr.py), exactly as steps 198/202 did.

Witness: fuzz_206.py, seeded differential fuzz, analytic
roots/minima/solutions cross-checked against SciPy (brentq,
minimize_scalar, Nelder-Mead, fsolve) and the documented
MathWorks contract (exitflags, output fields, problem struct,
matrix arguments, FunValCheck): 2,010 cases on each of seeds
206206 / 2718 / 42, mismatches 640 / 623 / 630 -- 1,893 /
6,030.  Exact today (0 mismatches on every seed): fzero values
(scalar guess, bracket, extra args, TolX, sin/exp families),
fzero error contract (same-sign bracket, NaN/complex at the
guess, vector-valued fun, bad guess), fminbnd values (interior,
endpoint, cos, abs kink, TolX, extra args) and budgets
(MaxIter/MaxFunEvals -> exitflag 0, huge TolX -> 1),
fminsearch values (quadratic n=1..3 row/column x0, matrix x0,
scaled Rosenbrock, extra args) and budgets, fsolve values
(linear, diagonal, coupled, extra args, consistent
overdetermined) and analytic Jacobian, output
iterations/funcCount/algorithm/message (+ fsolve
firstorderopt), FunValCheck 'on' rejecting NaN everywhere and
Inf in fsolve.  Excluded as unverified: fminbnd x1 == x2;
fzero reversed bracket; exact iteration/funcCount/message;
NaN objective with FunValCheck off; fsolve rectangular
exitflag semantics; Display text; single/int classes;
OutputFcn/PlotFcns.

Defect classes (counts summed over the three seeds, minimal
repro, expected, actual, exact patch):

1. fzero scalar-guess failure errors instead of returning
   NaN with a negative exitflag (fzero_fail_* 330/330:
   const 89, quad 87, sqrt 82, exp 72).
   [x,f,e] = fzero(@(x) 5, 1) is x = NaN, f = NaN, e = -6
   (no sign change detected); fzero(@(x) x^2+1, 0) is
   NaN/NaN/-3 (expansion reaches Inf); fzero(@(x) sqrt(x)+1, 1)
   is NaN/NaN/-4 (expansion crosses into complex values).
   Actual: EvalError in all three.  Patch in _fzero_builtin:
   inner f() gains a search phase -- a complex value during
   the interval search raises an internal fail(-4) and a
   NaN/Inf value fail(-3), unless FunValCheck is 'on' (then
   EvalError, as now for NaN/complex); a non-finite fx0 at
   the guess itself stays an EvalError (documented).  Remove
   the step > 1e16 cap: expand until a sign change, a
   fail(-3/-4), or non-finite candidates (constant function)
   -> fail(-6).  On fail, return _fzero_out(it, nan, nan,
   count, 0, opts, flag) instead of raising.

2. fzero output.intervaliterations missing
   (fzero_intervaliterations 210/210).  Documented field, 0
   for a bracket, >= 1 when the scalar-guess search ran;
   actual EvalError "field not in struct".  Patch:
   _fzero_out gains an interval_iters parameter (default 0),
   output fields become ["intervaliterations", "iterations",
   "funcCount", "algorithm", "message"]; the scalar branch
   counts expansion iterations (root at the guess = 0) and
   passes the count to every return site incl. the Brent
   return and the class-1 fail return.

3. fzero converges to a singular point but reports exitflag 1
   (fzero_singular 150/150).  [x,f,e] = fzero(@(x) 1/(x-1),
   [0 2]) is x ~ 1, |f| ~ 1e15, e = -5; fzero(@tan, 2) the
   same at pi/2.  Actual e = 1 ("root found").  Patch: after
   the Brent loop, a converged result with
   abs(fb) > 1e8 * max(1, abs(flo), abs(fhi)) (flo/fhi the
   bracket endpoint values) gets flag = -5 and a singular-
   point message in _fzero_out.  A steep true root is safe:
   its endpoint values scale with the slope, its fb does not.

4. fminbnd with x1 > x2 errors instead of exitflag -2
   (fminbnd_reversed 180/180).  [x,f,e] = fminbnd(@(x)
   (x-1)^2, 2, 0) is x = [], f = [], e = -2 (bounds
   inconsistent).  Actual EvalError.  Patch in
   _fminbnd_builtin at the `if not lo < hi` check (29342):
   lo > hi returns _multi_out(it, [_empty_array(),
   _empty_array(), _scalar_array(-2.0), output]) with output
   iterations 0, funcCount 0, algorithm "golden section
   search"; lo == hi keeps the current error (unverified).

5. fsolve rejects matrix x0 / matrix F
   (fsolve_matrix_x0 270/270).  Documented: x0 is a real
   vector or array, fun sees x in x0's shape and may return a
   matrix; the MathWorks example fsolve(@(x) x*x*x-[1 2;3 4],
   ones(2)) must solve.  Actual EvalError "x0 vector".
   Patch in _fsolve_builtin: drop `min(x0_mat.shape) != 1`
   (29051) and `min(out.shape) != 1` (29068); flatten
   column-major throughout -- x = x0_mat.ravel(order="F"),
   fun_vec reshapes vec.reshape(shape, order="F") and
   returns out.ravel(order="F"), the return reshapes
   x.reshape(shape, order="F") and
   fx.reshape(f_shape[0], order="F").  Jacobian stays
   numel(F)-by-numel(x0) in linear-index order.  Vector x0
   is unchanged (F order == C order there).

6. fsolve output.stepsize missing
   (fsolve_output_stepsize 150/150).  The algorithm string
   is "Levenberg-Marquardt", whose documented output carries
   stepsize (final step size); actual EvalError.  Patch:
   track the norm of the last accepted step in the LM loop
   (0.0 if none) and insert "stepsize" into the output
   StructArray after "algorithm".  firstorderopt stays
   numeric (existing tests pin it; MATLAB LM returns []
   there -- left as a design deviation, not fuzzed).

7. Problem-struct syntax missing for all four solvers
   (problem_struct 270/270).  p.objective = @(x) x-1;
   p.x0 = 0; p.solver = 'fzero'; x = fzero(p) is documented
   (fminbnd: p.x1/p.x2; optional p.options).  Actual
   EvalError "two inputs".  Patch: helper
   _solver_problem(name, a, keys) before _fzero_builtin --
   a single StructArray argument with an 'objective' field
   unpacks to [objective, *(p[k] for k in keys),
   p.options or []]; a present non-empty 'solver' field
   must equal name, a missing required field is an
   EvalError; otherwise a is returned unchanged.  Each
   builtin starts with a = _solver_problem(name, a, keys),
   keys ("x0",) except fminbnd ("x1", "x2").

8. optimset(@solver) handle form and optimset('lsqnonneg')
   missing (optimset_handle 106/180; the string forms of
   fzero/fminbnd/fminsearch already work).  optimset(
   @fminsearch).TolX is 1e-4; actual EvalError.  Patch in
   _optimset_builtin (28637): a lone FunctionHandle argument
   with .name set takes the same solver-defaults branch as
   the lone string (anonymous handle -> EvalError); add the
   "lsqnonneg" branch (Display "off", TolX left empty) to
   that defaults table.

9. MaxIter/MaxFunEvals = Inf crashes with OverflowError
   (options_bad_budget 89/270; NaN/fractional/0/negative
   already EvalError correctly).  Documented positive
   integer.  Patch in _solver_options (28850): the check
   becomes `isinstance(num, complex) or not
   np.isfinite(num) or num != int(num) or num < 1`.  The
   same unguarded pattern sits at 19190 and 52455 outside
   this family -- apply the same guard there.

10. FunValCheck 'on' rejects Inf in fzero/fminbnd/fminsearch
    (funvalcheck_inf 138/240; fsolve rejecting Inf and all
    rejecting NaN already correct).  Documented: FunValCheck
    does not error for Inf with these three solvers, which
    handle Inf.  fminsearch(@(x) Inf, 0, optimset(
    'FunValCheck','on')) returns fval = Inf; actual
    EvalError.  Patch: _objective (29210) errors only on
    isnan(v) (complex already errors above it); the fzero
    inner f() (28912) likewise errors only on NaN, with Inf
    during the interval search flowing into class 1's -3
    and Inf at the guess into class 1's guess EvalError.

Coordinator integration: apply the ten patches in mr.py,
re-run fuzz_206.py -- expected 0 mismatches on all three
seeds (6,030 cases) -- and test_fuzz206.py green.

Guard: test_fuzz206.py (green pins for the exact ordinary
contract; TestCoreDefects206 one test per class above, red
until the coordinator applies the mr.py patches).
"""


def register(H):
    # No new names: the solver family is core builtins and the
    # loader forbids redefining one.  See the docstring.
    return {}
