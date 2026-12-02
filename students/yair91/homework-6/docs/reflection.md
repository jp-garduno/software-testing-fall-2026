# Reflection on Test Driven Development

## Design impact

The clearest effect TDD had on this library system was on its seams. Because
every test had to construct only the object it was about, `Book`, `Member` and
`Library` ended up knowing very little about each other. `Book` counts copies
and nothing else. `Member` holds ISBN strings, not `Book` objects, so a member
test never needs a catalogue. The lending rules live in `Library`, which is the
only class that has to know both sides exist. I did not plan that layering on
paper; it fell out of wanting each test to be two or three lines of setup.

The second effect was on dates. The first fee test would have needed either a
fake clock or a loan backdated by two weeks. Making the date an argument with a
default of today was the cheaper option for the test, and it turned out to be
the better design: `borrow_book`, `return_book` and both fee methods can all be
asked "what would this cost on that day?", which is a question a real librarian
asks. A test-after version of this code would almost certainly have called
`date.today()` inside the methods and then needed mocks to test it.

## Challenges

Writing `return True` to make the first availability test pass felt like
cheating, and resisting the urge to write the real rule immediately was the
hardest habit to build. It paid off twice: the follow-up test for zero copies
was a real failing test rather than a formality, and in the late fee cycle the
earlier, almost trivial test was what forced the `max(..., 0)` clamp. Without
it I would have shipped a function that paid members for returning early.

The other difficulty was deciding what a test should assert. My first attempt at
"a member cannot return a book they never borrowed" passed before I wrote any
code, because `list.remove` already raises `ValueError`. I had written a test of
the standard library. Asserting on the message the library should produce made
it fail honestly.

## Benefits

Coverage came for free. I never once wrote a test to reach a line; the suite
reports 100% of statements and branches simply because almost every line was
written in answer to a failing test. The single exception, a guard I slipped in
without a test, is exactly the line coverage flagged, which was a neat
demonstration of why the discipline matters.

Refactoring was also genuinely cheap. Pulling the catalogue searches onto one
helper, moving the validation out of the constructor and replacing a comparison
with a `copies_on_loan` property were all done in minutes, because the suite
takes 0.03 seconds and answers immediately.

## Comparison with test-after

In homework 7 I wrote tests for code that already existed, and the tests
followed the shape the code happened to have. Here the opposite happened: the
order of statements inside `borrow_book` changed because a test asked about the
shelf rather than about the exception. That test caught a real defect, where a
refused loan still lost a copy. Writing it afterwards I would probably have
asserted that the error was raised, seen it pass, and never looked at the
shelf.

## When I would and would not use it

I would use TDD for business rules with clear inputs and outputs: pricing,
limits, validation, state changes. I would not use it to explore an unfamiliar
API or to lay out a screen, where I do not yet know what the right answer looks
like and the feedback is visual. For that I would spike first, throw the spike
away, then drive the real version with tests.

## What surprised me

How much of the design work happens while writing the test name. By the time I
had typed
`test_library_lending_past_the_member_limit_leaves_the_copy_on_the_shelf` I had
already decided what the method should guarantee. Next time I would commit even
smaller steps during the exploratory parts, and I would run coverage earlier
rather than at the end, since it turned out to be a good detector of code that
arrived without a test.
