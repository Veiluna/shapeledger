# ShapeLedger contract-check changes

| Rule | Path | Kind | Transition | Before | After |
| --- | --- | --- | --- | --- | --- |
| introduced | $/k:fixed | required | rule&#95;added | None | pass |
| lost-evidence | $/k:gone | allowed-types | became&#95;unknown | pass | unknown |
| new-evidence | $/k:arrived | allowed-types | became&#95;decidable | unknown | pass |
| new-failure | $/k:optional | allowed-types | new&#95;failure | pass | fail |
| recovered | $/k:fixed | max-nulls | recovered | fail | pass |
| retired | $/k:fixed | required | rule&#95;removed | pass | None |

New failures: 1

Aggregate sample evidence only. Changed rule definitions are not measurement regressions.
