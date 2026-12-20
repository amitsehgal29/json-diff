# json-diff

Compare two JSON documents and list the paths that were added, removed, or changed.

Standard library only. Python 3.9+.

## How it works

Objects are compared by key. A key only in the later document is `added`. A key only in the earlier document is `removed`. Shared keys are compared recursively.

Arrays are compared by index. Extra items at the end of either array are `added` or `removed`. Items are not matched by identity, so an insertion in the middle shows up as changes plus a trailing add or remove.

Paths use JSON Pointer notation. `~` in a key is written `~0`, and `/` is written `~1`. The document root is `/`.

`true` and `1` are different types. An integer and a float with the same value, such as `1` and `1.0`, are treated as equal.

## Usage

```bash
python3 json_diff.py samples/before.json samples/after.json
```

## Output

Stdout is a tab-separated table: operation, path, earlier value, later value. Values are JSON-encoded. The unused side of an add or remove is blank.

Stderr is one JSON summary with `added`, `removed`, `changed`, `differences`, and `status` (`identical` or `different`).

Exit codes: `0` identical, `1` differences found, `2` missing file or invalid JSON.

## Sample

`samples/before.json` and `samples/after.json` are fictional pipeline configs.

```text
$ python3 json_diff.py samples/before.json samples/after.json
op	path	before	after
changed	/owner	"data-platform"	"analytics"
changed	/retries	2	3
added	/schedule		"0 2 * * *"
added	/sources/2		"payments"
changed	/tags/env	"dev"	"prod"
added	/tags/region		"eu"
removed	/tags/tier	"gold"	
```

Stderr:

```json
{"added": 3, "changed": 3, "differences": 7, "removed": 1, "status": "different"}
```

Comparing a file with itself exits 0 and prints only the header.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## Limits

This is a structural comparison, not a JSON Patch generator and not a schema diff. Array order matters. Duplicate object keys follow the parser, which keeps the last value.
