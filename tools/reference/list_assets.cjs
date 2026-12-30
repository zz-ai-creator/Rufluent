// Check the list package licenses and both option glyphs against the locked install.
const fs = require('node:fs')
const assert = require('node:assert/strict')
const React = require('react')
const {renderToStaticMarkup} = require('react-dom/server')
const {CheckmarkFilled, Checkmark12Filled} = require('@fluentui/react-icons')
const kit = process.argv[2] || '../../crates/rufluent'
for (const [name,version] of [['react-list','9.7.1'],['react-combobox','9.17.10']]) {
  const root = './node_modules/@fluentui/' + name
  assert.equal(require(root + '/package.json').version,version)
  assert.deepEqual(fs.readFileSync(kit+'/licenses/'+name+'.txt'),fs.readFileSync(root+'/LICENSE'))
}
assert.equal(require('./node_modules/@fluentui/react-icons/package.json').version,'2.0.344')
assert.match(fs.readFileSync(kit+'/licenses/fluent-icons.txt','utf8'), /MIT License/)
const source = fs.readFileSync(kit+'/src/ROption.rv','utf8')
const expected = [CheckmarkFilled, Checkmark12Filled]
  .map(icon => renderToStaticMarkup(React.createElement(icon))).join('')
assert.equal(source.match(/<path fill="currentColor"/g)?.length,2)
assert.equal(expected.match(/<path[^>]* fill="currentColor"/g)?.length,2)
for (const pattern of [/viewBox="[^"]+"/g, / d="[^"]+"/g]) {
  const paths = source.match(pattern)
  assert.equal(paths?.length,2)
  assert.deepEqual(paths,expected.match(pattern))
}

const chevron = renderToStaticMarkup(React.createElement(require('@fluentui/react-icons').ChevronDownRegular))
for (const name of ['RDropdown','RCombobox']) {
  const control = fs.readFileSync(kit+'/src/'+name+'.rv','utf8')
  for (const pattern of [/viewBox="[^"]+"/g, / d="[^"]+"/g]) {
    assert.equal(control.match(pattern)?.length,1)
    assert.deepEqual(control.match(pattern),chevron.match(pattern))
  }
}
