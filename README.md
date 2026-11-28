# JSON Pointer Check

Validate RFC 6901 JSON Pointer syntax and resolve paths against a local JSON document. Results include only pointer ordinals, resolution status, and target type; document values and pointer tokens are not echoed. The input is read only. Python 3.11+; standard library only.

## Usage

```powershell
python json_pointer_check.py .\data.json /users/0/name /settings/theme
python json_pointer_check.py .\data.json "" # root document
python -m unittest discover -s tests -v
```

An empty pointer selects the root. `/` separates tokens; `~1` represents `/` and `~0` represents `~`. Array indexes must be canonical non-negative decimal integers; `-` is not an append token in this read-only resolver. Duplicate JSON object keys are rejected. Exit codes: `0` all pointers resolve, `1` a pointer is invalid or missing, `2` document/read error.

## License

MIT. See [LICENSE](LICENSE).
