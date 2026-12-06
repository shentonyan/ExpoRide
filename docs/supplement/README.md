# ExpoRide mathematical supplement

The [Hong Kong route replay](hong-kong-replay/) provides the expanded network results, route atlas and payment-policy verification.

This supplement gives the derivations for the Hong Kong delivery-order replay. The participation calculation starts after a candidate detour has passed the deadline and exposure checks. All payoffs are scenario values in Hong Kong cents. The sensor readings, delivery decisions and payments have different evidential status. The algebra below describes the decision rule and its assumptions.

## A. Who would accept the posted quote?

The supervisor first chooses routine or expedited verification. The platform then decides whether to issue the system's fixed quote $b$, and the rider can accept or decline. Let $p_j$ be the assumed probability of on-time settlement in mode $j$, and let $\delta$ be the fraction of value retained when compensation arrives late. The model uses the same settlement factor for the rider and the platform:

$$
q_j=p_j+(1-p_j)\delta,\qquad 0<p_j\le1,\quad 0\le\delta\le1.
$$

A rider with detour cost $C$ earns $q_j b-C$ from acceptance and zero from declining. Acceptance therefore requires $q_j b>C$. Anticipating a refusal, the platform earns $-F$ if it posts, where $F\ge0$ is the posting cost. It can instead stay out for zero. If the rider would accept, the platform posts only when $q_j(V-b)-F>0$, where $V$ is the nominal value of a completed detour. Equality leaves either party with its outside option. Since $q_j>0$, the two strict conditions are equivalent to

$$
\frac{C}{q_j}<b<V-\frac{F}{q_j}.
$$

There is a **real-valued** quote in this interval precisely when $q_j V>C+F$. The replay posts a particular whole-cent amount. An open interval can be nonempty yet contain no integer, and even an interval containing an integer may exclude the quoted amount. The replay tests the actual quote.

## B. When does expedited review pay?

Let $I_j$ equal one when the rider and platform participate under mode $j$, and zero otherwise. The supervisor assigns value $H\ge0$ to a completed detour and pays an extra $K\ge0$ for expedited review. Subtracting routine payoff $H I_R$ from expedited payoff $H I_E-K$ gives the decision rule

$$
H(I_E-I_R)>K.
$$

A tie retains routine review. If routine review already secures the detour, the incremental public benefit of expediting is at most zero. If expediting changes refusal to participation, it is worth paying for exactly when $H>K$.

In the Mong Kok illustration, the printed inputs are $b=9$, $C=7.8805$, $V=18$, $F=1$, $H=14.924$ and $K=3$. Routine and expedited review use $p_R=0.75$ and $p_E=0.95$. Under routine review the platform's margin is positive whenever the rider accepts, so the rider's cutoff determines participation:

$$
9(0.75+0.25\delta)>7.8805
\quad\Longleftrightarrow\quad
\delta>\frac{2261}{4500}\approx0.502444.
$$

At $\delta=0.50$, the rider would lose $0.0055$ cents under routine review. Expedited review gives the rider $0.8945$ cents, the platform $7.775$ cents and the supervisor $11.924$ cents. At $\delta=0.51$, routine review is sufficient and the supervisor saves three cents. The arithmetic uses the report's rounded example inputs. The simulation compares floating-point differences with a tolerance of $10^{-9}$.

## C. Why are two road-contrast scenarios sufficient?

On link $e$, let $c_e$ be the estimated hourly background and $a_e$ the assumed road-class offset. Both routes use the same multiplier $\lambda$ for all offsets. With fixed traversal times $t_e$ in seconds and ventilation $v$ in cubic metres per hour, the inhaled mass on a route $r$ is

$$
D_r(\lambda)=\frac{v}{3600}\sum_{e\in r}t_e(c_e+\lambda a_e).
$$

For a fixed fastest route $f$ and a feasible alternative $a$, the lower saving after the concentration-error allowance $\varepsilon$ is

$$
L(\lambda)=D_f(\lambda)-D_a(\lambda)
-\frac{\varepsilon v}{3600}(t_f+t_a).
$$

Here $t_f$ and $t_a$ denote total route times. The route pair stays fixed during this comparison, and the error allowance does not depend on $\lambda$. Segment concentrations remain nonnegative over the tested interval. The saving is therefore affine in $\lambda$. At any point between the two endpoints it is a convex combination of the endpoint savings. Its minimum is the smaller endpoint value, so the detour passes throughout the interval if and only if both endpoint savings are positive. The routing calculation takes this minimum separately for each feasible alternative and then selects the alternative with the largest minimum.

This argument concerns a common multiplier. Independently varying each link's offset, changing the travel times with pollution, or introducing concentration clipping inside the interval would require a different calculation. The proof does not estimate how well the assumed offsets describe two streets.

## Checking the proofs

The source files are [ExpoRideGame.lean](ExpoRideGame.lean) for sections A–B and [RobustSaving.lean](RobustSaving.lean) for section C. The latter checks the convex-combination step and the strict positivity equivalence. The pinned compiler and library are Lean 4.34.0 and mathlib v4.34.0. With Elan and Git installed, run the following from this directory.

```sh
lake update
lake exe cache get
lake env lean ExpoRideGame.lean
lake env lean RobustSaving.lean
```

Lean checks the model algebra and the printed example. Whether riders would accept these amounts, whether expedited review changes settlement times and whether the detour lowers personal exposure are empirical questions. For the proof assistant, see [de Moura and Ullrich (2021)](https://doi.org/10.1007/978-3-030-79876-5_37).
