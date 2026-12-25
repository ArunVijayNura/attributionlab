# Brief: AttributionLab

## Problem

Budget meetings often turn into arguments about whose dashboard is right. Each attribution model gives a different answer with the same confidence, and the choice of model quietly decides which channel gets cut.

## Users

| User | Decision they face |
|---|---|
| **Growth lead** | Which channel do I cut when the budget shrinks? |
| **Performance marketer** | How do I defend a channel that never gets the last click? |
| **Analyst** | Which model should the dashboard show, and what warning goes beside it? |

*These are starting assumptions, not interview findings.*

## What a real version would do

1. Show all five models side by side, never only one.
2. Flag channels where the models disagree strongly: **"not settled, test this"**.
3. Rank those channels by spend, so the first test is the one worth most.
4. After a test, show the tested result in place of the modelled one, with its date.

## Metrics

- **North star:** share of ad spend whose effect has been tested in the last 12 months.
- **Success:** budget changes that cite a test, not only a model.
- **Guardrail:** the data checks pass on every build. A wrong number shown with confidence is worse than none.

## Not doing

Building a sixth attribution formula. The two-worlds result shows that a better formula on the same clicks can't answer the question.
