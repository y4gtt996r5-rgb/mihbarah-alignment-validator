# Contributing

To report a missed alignment problem or false alarm, open an issue with a short invented Arabic–Indonesian example, the command you ran, the result you expected and the result you observed. Include your Python version. Please avoid book excerpts, private links, account details and generated audit files.

For changes to a detection rule, add a test that demonstrates the problem and a nearby case that should pass. Run `python3 -m unittest -v` on macOS or Linux, or `py -3 -m unittest -v` in Windows PowerShell. Mention any cases that still require human review in your pull request.
