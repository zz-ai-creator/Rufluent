// Compare the bundled path with the exact installed Fluent UI System Icons export.
const fs = require('node:fs')
const assert = require('node:assert/strict')
const React = require('react')
const {renderToStaticMarkup} = require('react-dom/server')
const {MoreHorizontalRegular} = require('@fluentui/react-icons')
const kit = process.argv[2] || '../../crates/rufluent'
assert.equal(require('./node_modules/@fluentui/react-icons/package.json').version, '2.0.344')
assert.match(fs.readFileSync(kit+'/licenses/fluent-icons.txt','utf8'), /MIT License/)
const source = fs.readFileSync(kit+'/src/RAvatarGroupPopover.rv','utf8')
const expected = renderToStaticMarkup(React.createElement(MoreHorizontalRegular))
assert.equal(source.match(/viewBox="[^"]+"/)[0],expected.match(/viewBox="[^"]+"/)[0])
assert.equal(source.match(/<path[^>]*><\/path>/)[0],expected.match(/<path[^>]*><\/path>/)[0])
