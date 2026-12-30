import { spawnSync } from 'node:child_process'
import { createRequire } from 'node:module'
import { resolve } from 'node:path'

const require = createRequire(import.meta.url)
let tool = 'oxlint'
if (process.platform === 'win32') {
  try {
    require('@oxlint/binding-win32-' + process.arch + '-msvc')
  } catch (error) {
    if (!['ERR_DLOPEN_FAILED', 'MODULE_NOT_FOUND'].includes(error.code)) throw error
    console.warn('Oxlint native binding unavailable. Running ESLint with React checks.')
    tool = 'eslint'
  }
}
const executable = tool === 'eslint' ? 'eslint/bin/eslint.js' : 'oxlint/bin/oxlint'
const child = spawnSync(process.execPath, [resolve('node_modules', executable), ...process.argv.slice(2)], { stdio: 'inherit' })
if (child.error) throw child.error
process.exitCode = child.status ?? 1
