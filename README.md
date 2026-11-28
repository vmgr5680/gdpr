# GDPR rules, applied

Companion code for the Medium article on the GDPR (General Data Protection
Regulation): the rules, and how each one applies to one example app.

The example, "HelpDesk AI", is illustrative: an AI support assistant run by a
company in India that sells to customers in the EU. One customer, Maria Keller,
asks for her data and then asks for it to be deleted.

```bash
python3 parts/rules.py            # prints every result the article quotes
python3 -m pytest -q              # pins those results
```

`parts/rules.py` has one function per article section, in article order:
`scope()`, `personal_data()`, `lawful_basis()`, `access_request()`,
`erasure_request()`, `automated_decision()`, `processors()`, `breach_clock()`,
`fine_ceiling()`. Building blocks (`Activity`, `add_months`, ...) live in
`src/gdpr_rules/`.

Standard library only. This is a teaching model of the regulation, not legal advice.
