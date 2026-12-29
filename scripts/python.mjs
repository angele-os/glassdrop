// Runs Python whatever its name is on this computer: python3, python, or py on Windows. Used by the scripts of package.json.
import { spawnSync } from 'node:child_process';

const names = process.platform === 'win32' ? [['py', '-3'], ['python']] : [['python3'], ['python']];
for (const [command, ...first] of names) {
  if (spawnSync(command, [...first, '-c', 'import sys; sys.exit(sys.version_info < (3, 9))']).status === 0) {
    process.exit(spawnSync(command, [...first, ...process.argv.slice(2)], { stdio: 'inherit' }).status ?? 1);
  }
}
console.error('Python 3.9 or later was not found.');
process.exit(1);
