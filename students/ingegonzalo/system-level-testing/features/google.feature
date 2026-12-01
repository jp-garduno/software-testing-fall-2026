Feature: Google
  Como usuario
  Quiero poder hacer busquedas

  Scenario: Buscar Python
    Given estoy en google.com
    When escribo "Python" en el buscador
    And yo presiono enter
    Then ver los resultados