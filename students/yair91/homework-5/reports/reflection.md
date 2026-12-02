# Reflection

**What was most challenging about achieving high coverage?**

The error paths. Happy-path tests wrote themselves and stalled at 51% of the
project, because half of TaskFlow only runs when something fails: a database
that drops the connection mid-insert, an SMS gateway that times out three
times, a delete that removes nothing. Those lines cannot be reached by using
the system correctly. Reaching them meant designing for it — injecting the
database client, the gateway clients, the sleep function and even the clock —
and once the dependencies were injectable, the last 15 points of coverage
took one parametrized test per failure shape. The real difficulty was not
writing tests, it was noticing that unreachable code is a design complaint.

**How does white box testing differ from black box testing?**

In homework 4 I derived tests from the specification and never opened the
implementation; the partitions and boundaries came from the rules. Here I
read the code and asked which lines had never run, which branch had only gone
one way, which `except` had never fired. Black box testing tells me whether
the system does what it promised. White box testing tells me which parts of
the system nobody has observed. They answer different questions, and the
second one is useless alone: a fully covered implementation of the wrong rule
is still wrong.

**Will you use code coverage in future projects?**

Yes, as a floor and not a score. Coverage pointed me at every gap I had
missed, and it also let an off-by-one in the date filter pass at 100% until a
mutation exposed it. I will keep a gate near 80%, read the missing-lines
column rather than the percentage, and trust mutations to judge the tests.
