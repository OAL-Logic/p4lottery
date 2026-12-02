# Searching Past Drawings

The command `pattern-search` ranks the historical draws by how many numbers they share with a set that you give.

## Where to find it

```bash
./p4lottery pattern-search br/lotofacil --numbers 1,2,3,5,8,13 --top 10 --min-overlap 4
```

| Option | Meaning |
|---|---|
| `--numbers`, `-n` | The numbers to search for (required). |
| `--top` | How many best matches to show. The default is 10. |
| `--min-overlap` | Show only draws that match at least this many numbers. |

## What it computes

For each past draw, the overlap is the size of the intersection with your set. The command sorts the draws by overlap.

## How to read it

- If draws are independent, the overlap of a set of $s$ numbers with a draw has mean $s \cdot k / N$.
- A past draw that is similar to your set tells you nothing about the next draw.
- With thousands of draws, some of them will match many of your numbers by chance. The best match of a large history is always high.

## Code

`engine/cli/commands/pattern_search.py`.
