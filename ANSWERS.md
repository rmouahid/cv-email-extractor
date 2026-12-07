# How I would check the output before anyone trusts it

I would not trust the output because it looks right. I would check it at three
levels.

**On every run.** The script looks for each extracted value in the email and
marks it `UNVERIFIED` if it is not there. This catches invented values, but not
a real value given to the wrong person, such as a referee's phone number.
Missing values say "Not stated", and contradictions are all shown.

**Before using it.** `check.py` compares the output with the expected answers.
It scores 20/20, but on five made-up emails, so this is only a first check. I
would label 50 to 100 real, anonymised emails by hand, without looking at the
output, and keep some unseen while adjusting the prompt. I would measure
accuracy per field and count wrong values separately from missing ones, because
a wrong visa status is worse than a blank. I would rerun this after any change
to the prompt or model.

**Once in use.** A person would review every row that is unverified,
contradictory, missing a value or in error, plus a random sample of the others.
Visa status would always be confirmed with the candidate before any decision.
