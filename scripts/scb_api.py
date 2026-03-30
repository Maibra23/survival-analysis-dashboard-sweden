"""SCB Statistikdatabasen API client.

Fetches real Swedish aggregate statistics from the pxweb REST API
at https://api.scb.se/OV0104/v1/doris/ for calibrating the
simulation engine and overlaying on dashboard visualizations.

Tables:
    - Marriage/divorce counts (BE/BE0101/BE0101A/ManadGiftSkilsm)
    - Marriage duration at divorce (BE/BE0101/BE0101A/AktenskapVaraktighet)
    - Divorce by age group
    - Education distribution (UF/UF0506)
"""
