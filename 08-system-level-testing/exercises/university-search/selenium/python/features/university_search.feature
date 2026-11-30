Feature: Search on university home pages
  As a prospective student
  I want to use the search box on the home page of each university
  So that I can find information about programs, scholarships and graduate studies

  Scenario Outline: Searching for "<term>" on the <university> home page
    Given I am on the "<university>" home page
    When I search for "<term>"
    Then the search results should be for "<term>"
    And I should see at least one result

    Examples:
      | university | term      |
      | ITESO      | carreras  |
      | ITESO      | becas     |
      | ITESO      | posgrados |
      | Tec        | carreras  |
      | Tec        | becas     |
      | Tec        | posgrados |
      | UVM        | carreras  |
      | UVM        | becas     |
      | UVM        | posgrados |
