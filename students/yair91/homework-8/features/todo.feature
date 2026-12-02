Feature: Todo management
  As a user
  I want to manage my todo list
  So that I can keep track of my tasks

  Background:
    Given I am on the todo page

  Scenario: Add a new todo
    When I add a todo "Buy groceries"
    Then I should see 1 todo(s)
    And the first todo should be "Buy groceries"

  Scenario: Complete a todo
    Given I have a todo "Read book"
    When I mark the first todo as complete
    Then the first todo should be marked as done
    And the active count should be 0

  Scenario: Reopen a completed todo
    Given I have a todo "Read book"
    When I mark the first todo as complete
    And I mark the first todo as complete
    Then the first todo should not be marked as done
    And the active count should be 1

  Scenario: Delete a todo
    Given I have a todo "Old task"
    When I delete the first todo
    Then I should see 0 todo(s)

  Scenario: Edit the text of a todo
    Given I have a todo "Buy bread"
    When I change the first todo to "Buy whole wheat bread"
    Then the first todo should be "Buy whole wheat bread"

  Scenario: Clear the completed todos
    Given I have the following todos:
      | text   | completed |
      | Task 1 | false     |
      | Task 2 | true      |
    When I clear the completed todos
    Then I should see 1 todo(s)
    And the first todo should be "Task 1"

  Scenario Outline: Filter todos
    Given I have the following todos:
      | text   | completed |
      | Task 1 | false     |
      | Task 2 | true      |
      | Task 3 | false     |
    When I filter by "<filter>"
    Then I should see <count> todo(s)
    And the selected filter should be "<filter>"

    Examples:
      | filter    | count |
      | All       | 3     |
      | Active    | 2     |
      | Completed | 1     |
