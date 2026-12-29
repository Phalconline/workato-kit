# JavaScript steps: code style

How the code of a *JavaScript snippets by Workato* step is written, tested and changed, so that a
person who opens the step understands it without running it. This page is the convention behind
the rule **A code step can be read** of [AGENTS.md](../../AGENTS.md).

It covers new steps and steps whose code is changed. An older step is brought to this style when
its code changes next, or when a person asks for it. It does not cover Ruby and Python steps, but
the section "Does it need code" holds for them too.

## In one screen

1. **Top to bottom:** `require`, constants, `exports.main`, helpers, and long data last.
2. **`exports.main` reads like a summary:** clean the input, decide, return. The details are in
   helpers with names.
3. **Every number, pattern and word with a meaning has a name.** The unit is in the name:
   `TIMEOUT_MS`.
4. **Leave early.** An `if` that returns, not an `if` around the rest of the code.
5. **Inputs and outputs are `snake_case`, names in the code are `camelCase`**, in whole words.
6. **Every `return` gives the same fields**, and the output schema lists all of them.
7. **Comments say why.** What the step does is said by its step comment.
8. **Lists and settings live outside the code:** in a data table or a project property.

## Does it need code

Code is the part of a recipe that is hardest to read and to check from the outside, so it is the
last choice, not the first:

| The work | Use |
|---|---|
| Trim, change case, format a date, pick a default | a formula in the field |
| Compare a value and branch | an IF step |
| Look a value up in a list | a search in a data table |
| Call an API | the app's connector or the HTTP connector: the connection holds the credential, and the job shows the request |
| Several rules that together give one answer; parse or build a structure | a JavaScript step |

One step answers one question, and its name says which: a verb and an object, `Check voucher
code`. When the name needs an "and", look for two steps. A step longer than about 60 lines, data
not counted, is a sign of the same.

## Layout

1. Libraries, only when the code uses them: `const fetch = require('node-fetch');`
2. Constants.
3. `exports.main`: clean the input, decide, return.
4. Helpers, in the order `main` calls them.
5. Long data, only when it cannot live outside the code.

- A helper is a `function` declaration: it is hoisted, so it can always stand below the code that
  calls it. Short callbacks are arrow functions: `.map((part) => part.trim())`.
- A helper gets what it needs as arguments and returns a result. It changes nothing outside
  itself.
- `exports.main` has at most about 20 lines, a helper about 15. Each can be described in one
  sentence.
- At most two levels of nesting inside a function. A third level becomes a helper.
- No nested ternaries, and no flag set to `false` at the top and changed further down: return the
  answer where it is known.

## Names

| What | Style | Example |
|---|---|---|
| Constant | `UPPER_SNAKE_CASE`, with its unit | `MAX_CODE_LENGTH`, `TIMEOUT_MS` |
| Variable, helper | `camelCase` | `orderLines`, `accountId` |
| Helper | starts with a verb | `parseRow`, `sumLines` |
| Yes or no | starts with `is`, `has` or `can`, never negated | `isWellFormed`, not `isNotValid` |
| Input and output field of the step | `snake_case`, as in the rest of a recipe | `account_id`, `is_valid` |

- Whole words: `quantity`, not `qty`; `row`, not `r`. A one-letter name is for nobody, a callback
  included.
- The name says what is inside: a list of refused codes is `REFUSED_CODES`, not `LIST`.
- Rename an input where it arrives: `({ account_id: accountId })`.
- **Do not rename an output field of a step that is in use for style alone.** Later steps read it
  by name: rename it only together with every step that reads it. The same holds for the words a
  field can return.

## Input and output

- **Clean each input once, at the top.** Any input can arrive blank, and a date arrives as a
  string: `String(value ?? '').trim()`, `new Date(when)`. Ask of each input what a blank one
  does: a comparison with `new Date(undefined)` is always `false`, so a check built on it can let
  a blank date pass.
- Values enter only through the input fields. Never put a datapill into the code.
- A host, an id, a list or a threshold that a person may change comes from a project property
  through an input field. A constant in the code is only for a limit that belongs to the logic.
- Every `return` gives the same fields. A field the output schema does not list is invisible to
  the recipe: add it to the schema or do not return it.
- A yes or no is a real `true` or `false` in a Boolean field, not the text `'true'`.
- More than two outcomes are one field with a word for each: `accepted`, `refused`,
  `unavailable`. The recipe doc lists the words.

## A long list lives in a data table

A list of up to about 20 entries can be a constant. A longer one goes to a data table of the
project: it changes without a deployment, and the code stays visible.

- **A search step before the code looks the value up**, with one filter on the column, an equals
  operand and a limit of 1. The code gets the value the search found as an input
  (`listed_code`), not the whole list.
- **The code compares the found value once more** where the match has to be exact, and gives the
  verdict. The filter of the table is not as strict as the code (observed:
  [recipe-builder-traps.md](../knowledge/workato/recipe-builder-traps.md), "Data tables").
- **Cut a value that comes from outside** before the search, with a formula in the filter field
  such as `.slice(0, 500)`: a filter value that is too long is refused (observed, same note).
- **Know what an empty table does.** A list of refused values that is empty refuses nobody; a
  list of allowed values that is empty refuses everybody. Neither raises an error. The recipe doc
  says which it is, and the rows are in Prod before the recipe that reads them
  (`workato-prod-deploy`).

When a long list has to stay in the code, it is the last thing in the step, sorted, with lines of
normal width. Never one line of thousands of characters, and never above the logic.

## Comments

- Say why, or what surprises: a rule of another system, a case that looks wrong and is meant. Do
  not repeat the code.
- A comment stands on its own line above the code it explains.
- A regular expression gets a name and one example of a text it matches.
- No banners such as `// --- Validate ---`: a helper with a name does that job.
- No commented-out code, no history and no ticket number (rule **A description describes**).
- A comment inside the code changes together with the code. The step comment next to it belongs
  to the person who wrote it (rule **Comments and descriptions belong to people**).

## Errors and calls

- **Expected:** return an outcome the recipe acts on. **Unexpected:** let it throw, so that the
  job fails and shows the line.
- A `catch` is for a failure the recipe can live with. It returns an outcome the recipe handles,
  and a comment says why going on is right. Never an empty `catch`.
- Every call has its own timeout, well below the 30 seconds Workato gives the step, and every
  promise is awaited.
- `throw new Error('...')` with a sentence a person can act on. No credential and no personal
  data in it, and no `console.log` in a saved step: both end up in job history.
- A step that receives a credential or personal data of people outside the organization has "Mask
  data" on ([data-masking.md](data-masking.md)).

## Format

These settings are a choice, made once so that nobody makes it per step. A workspace whose
developers already have a JavaScript standard follows that one, and records it in
[decisions.md](decisions.md).

- 4 spaces, single quotes, semicolons, a comma after the last item of a multi-line list, lines up
  to 100 characters: a step is read in a field of the recipe editor;
- `const`; `let` only for a value that changes; never `var`;
- braces on every `if`, also with one line inside;
- `===`, never `==`;
- a blank line before a `return` that follows other statements, and after a group of
  declarations; no columns aligned with spaces.

Where Prettier is installed, it does the first line of that list:

```bash
prettier --no-config --tab-width 4 --single-quote --print-width 100 --write tmp/js/after.js
```

## Example

A step of `[SO] REC | New order` decides whether the voucher code of an order counts.

**Before.** The first thing a reader meets is a line of thousands of characters. `c`, `a` and `x`
have to be decoded, and `reason` is there for one of three answers:

```js
exports.main = async (input) => {
  const LIST = ["SPRING10","WELCOME5", /* ... thousands of codes on this line */];
  const c = String(input.code || '').trim().toUpperCase();
  if (!/^[A-Z0-9]{4,20}$/.test(c) || !LIST.includes(c)) {
    return { is_valid: false };
  }
  const a = String(input.protected_accounts || '').split(',').map(x => x.trim()).filter(x => x);
  if (a.some(x => x == input.account_id)) {
    return { is_valid: false, reason: 'protected' };
  } else {
    return { is_valid: true };
  }
};
```

**After.** `main` tells the whole story, and each rule can be read on its own. The list is a data
table now: the step before searches it and hands the code it found over as `listed_code`.
`is_valid` and the word `protected` stay as they were, because later steps read them. The word
`unknown` is new: that answer had no `reason` before:

```js
// A code as it is printed on a voucher, for example "SPRING10".
const VOUCHER_CODE = /^[A-Z0-9]{4,20}$/;

exports.main = async ({
    code,
    listed_code: listedCode,
    account_id: accountId,
    protected_accounts: protectedAccounts,
}) => {
    const voucherCode = clean(code).toUpperCase();

    // The search before this step hands over the code it found, or nothing.
    if (!VOUCHER_CODE.test(voucherCode) || voucherCode !== clean(listedCode).toUpperCase()) {
        return refused('unknown');
    }

    if (isListed(accountId, protectedAccounts)) {
        return refused('protected');
    }

    return { is_valid: true, reason: '' };
};

function clean(value) {
    return String(value ?? '').trim();
}

// The project property lists account ids with commas between them, for example "A-17, A-42".
function isListed(accountId, list) {
    return clean(list).split(',').map(clean).filter(Boolean).includes(clean(accountId));
}

function refused(reason) {
    return { is_valid: false, reason };
}
```

Run side by side over several hundred combinations of inputs, the two gave a different `is_valid`
for one kind only: an account id with a space around it counted as not protected before. That is
what the comparison below is for.

## Write, test, push

The recipe holds the only copy of the code that runs. In the raw JSON it is one long line, the
`code` of the step's `input`, so write it to a file to read it, and to compare two versions.

1. **Work in a file** below `tmp/`, for example `tmp/js/after.js`. The code is a plain Node
   module, so call `main` with a normal input, a blank one and a wrong one:

   ```bash
   node -e "require('./tmp/js/after.js').main({ code: 'spring10' }).then(console.log)"
   ```

2. **Compare a rewrite with the old code.** Save the code of the recipe as `tmp/js/before.js`,
   run both over the same inputs, the blank and the malformed ones included, and look at every
   difference. Each is a bug of the new code or a bug of the old one: say which in your report.
3. **Read `exports.main` alone.** If it does not tell what the step does, a name is wrong or a
   helper is missing.
4. **Put it into the recipe** by the push procedure (`workato-recipe-edit`). A new input or
   output field also goes into the step's schema, which the raw JSON holds in two places
   (observed: [recipe-builder-traps.md](../knowledge/workato/recipe-builder-traps.md), "The
   fields of a code step are stored twice").
5. **Read the saved code back** from the raw JSON and compare it with your file.
6. **Say what is proven.** A run on your machine proves the logic, not the step: the libraries,
   the datapills and the schema are proven by a job. Name the run that would prove it and ask
   (rule **No jobs on your own**).

**The same code in two recipes.** A step cannot load code of your own from elsewhere (documented:
user-provided libraries are not supported). A step that exists in two recipes therefore has the
same text and the same name in both, and is changed in both in one task; each recipe doc names
the other recipe. When a third recipe needs it, it becomes a recipe function.

## What Workato gives the code

Documented: <https://docs.workato.com/en/connectors/javascript.html>.

| Topic | Fact |
|---|---|
| Runtime | Node.js 20.11.0, CommonJS: the code exports `main`, and a library comes with `require` |
| Libraries | what Node.js 20.11.0 brings, `node-fetch`, `lodash`, gRPC and Google Protobuf. Libraries of your own are not supported |
| Limits | 30 seconds, 256 MB of memory with the libraries and the inputs, 1 MB of code |
| Dates | an input field of the type Date arrives as a string |
| `console.log` | shown in the job, only when it is called inside `exports.main` |

Not on that page:

- Observed: constants, `function` declarations and arrow functions outside `exports.main` work.
- Observed: the output of every JavaScript step has a field `log` that no schema lists. It holds
  what `console.log` wrote.
- Your machine may run a newer Node.js. `Object.groupBy` came with Node.js 21 and `Set` methods
  such as `union` with Node.js 22: code that uses them runs there and fails in Workato.

## Where the rules come from

The documentation of Workato and of similar platforms says how a code step works, not how its
code should read. The rules are put together from guides for the closest kind of code, a one-file
script with one exported entry:

| Source | Taken |
|---|---|
| *Define Lambda Event Function handler in Node.js* (AWS Lambda documentation) | a thin entry, the logic apart from it, settings outside the code |
| *Google TypeScript Style Guide* | function declarations for named functions, clear names, comments that add information, throw only `Error` |
| *Clean Code JavaScript* (the public repository of that name) | the caller above the function it calls, names that can be searched, no banners |
| the pages of n8n, Zapier and HubSpot on their code steps | code after everything the platform offers, declared inputs, one returned structure, a throw for a failure the platform should show |
