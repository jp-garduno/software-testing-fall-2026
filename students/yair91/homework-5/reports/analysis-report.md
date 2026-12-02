# White Box Testing and Coverage — Analysis Report

## Coverage metrics achievement

The suite ends at 100% statement and 100% branch coverage of `src/`
(292 statements, 94 branches, 155 tests, 0.16 s), well above the 80% targets.
It did not start there. Unit tests on the `Task` model alone gave 51% of the
project; integration tests with doubles took it to 87%; failure injection to
95%; a last targeted suite closed the rest. The most effective move was not
writing more tests of the same kind, it was changing what I substituted:
running the service against a real `TaskRepository` backed by an in-memory
fake database, instead of a mocked repository, lifted the repository from 38%
to 94% without a single test aimed at it. The hardest code to cover was the
code that only runs when something breaks — the `except` clause that turns a
driver failure into a `DatabaseError`, and the retry loop in the notification
gateway — and those were the last gaps to close.

## Challenges in reaching coverage goals

Two obstacles were real. The first was time. `is_overdue` and the due-date
rule both read the clock, so a test either waits or lies. Routing every
timestamp through one `current_time()` function in `src/task.py` and patching
it made boundary cases such as "exactly at the due date" testable in
microseconds. The second was that unreachable-looking code is usually a design
signal: if I cannot make a branch run, the dependency is in the wrong place.
Injecting the sleep function into `NotificationService` made the retry loop
reachable and kept the suite fast. Returns did diminish, but later than I
expected: the last five points were cheap because the remaining gaps were all
error handling, and one parametrized test per shape closed them.

## Benefits of mocking external dependencies

Mocking bought speed, determinism and access. The suite runs in 0.16 seconds
with no database and no network, so I ran it after every edit, and failures
became legible: when the service is the only real object in a test, a red
test is a bug in the service. Above all it gave access to states I cannot
produce on demand — a connection reset mid-insert, three consecutive SMTP
timeouts, a delete that removes nothing. The cost is that mocks encode
assumptions, so a double that returns what I wish the driver returned proves
nothing. I used `Mock(spec=...)` so a double cannot grow a method the real
class lacks, and preferred a working fake wherever a canned answer would have
made the test a transcript of the production code.

## Trade-offs between coverage and test quality

Chasing 100% was worth it here because the system is small and every branch is
a business rule. It does not generalise, and the assignment proved why: at
100% coverage the suite still passed when I changed the search window's lower
bound from inclusive to exclusive. The line had run, so coverage was
satisfied, and the behaviour was wrong; of seven mutations, that was the only
one missed. I wrote no test purely for the counter, but the exercise showed
what the counter is: it finds code nobody looked at, and says nothing about
code someone looked at badly.

## Lessons learned about white box testing

What surprised me was how much coverage depends on design rather than effort:
every gap I struggled with disappeared once the dependency was injected
instead of imported. Next time I would run the mutations earlier, because they
tell me which assertions are decorative. In future projects I will keep
coverage as a gate at around 80% and treat anything above it as a prompt to
ask a better question about the tests.
