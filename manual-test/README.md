# count-lines

A small Node.js CLI that counts lines from standard input. Blank lines count, and a final line can end with or without a newline.

```sh
printf 'alpha\nbeta\n' | node count-lines.js
# 2
```

Use `node count-lines.js --help` for usage. Unknown arguments exit with status 1.

The implementation is in `count-lines.js`. Run the CLI tests with `node --test count-lines.test.js`.
