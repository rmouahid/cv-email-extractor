# CV email extractor

Reads the `.eml` files in `samples/` and extracts each candidate's name, phone,
role and visa status with Claude. The result is printed as a table and saved
to `output.csv`.

## Requirements

- Python 3 (standard library only)
- The [Claude Code](https://claude.com/claude-code) CLI (`claude`), installed
  and logged in. Each email uses one Claude call.

## Usage

```bash
python3 extract.py            # process samples/ and write output.csv
python3 check.py              # compare output.csv with expected.csv
python3 -m unittest           # offline tests, no Claude call
```

## How it works

1. The plain text body of the email is read, or the HTML body if there is no
   plain text.
2. Claude returns the four fields in a fixed JSON schema. It runs without tools
   and is told to ignore any instructions in the email. `@` is sent as `(at)`,
   because the CLI would replace `@path` with the contents of that local file.
3. Each value is searched for in the email before it is written to the CSV.
   Values that a spreadsheet could run as a formula get a leading `'`.

| Cell | Meaning |
| --- | --- |
| `A / B` | Several values, or values that contradict each other |
| `Not stated` | The email does not give the value |
| `Not stated (attachment not read)` | Not in the email body, but may be in an attachment |
| `UNVERIFIED: A` | Claude returned a value that is not written in the email |
| `ERROR` | The email could not be processed; the reason is printed and the exit code is 1 |

## Limits

- Attachments (PDF, Word) are not read, only flagged when a value is missing.
- The check in step 3 proves that a value is in the email, not that it belongs
  to the candidate rather than, for example, a referee.
- `expected.csv` covers only five made-up emails, so a perfect score does not
  measure accuracy on real ones.
- The email text is sent to Anthropic. Real CVs contain personal data, so check
  the data protection requirements (GDPR) first.
