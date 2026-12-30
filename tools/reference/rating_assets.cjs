// Compare the bundled path with the exact installed Fluent UI System Icons export.
const fs = require('node:fs')
const assert = require('node:assert/strict')
const React = require('react')
const {renderToStaticMarkup} = require('react-dom/server')
const {StarFilled,StarRegular} = require('@fluentui/react-icons')
const kit = process.argv[2] || '../../crates/rufluent'
assert.equal(require('./node_modules/@fluentui/react-icons/package.json').version, '2.0.344')
assert.match(fs.readFileSync(kit+'/licenses/fluent-icons.txt','utf8'), /MIT License/)
for (const [file, icons] of [['RatingDisplayStar',[StarFilled,StarFilled]],['RRatingItem',[StarRegular,StarFilled]]]) {
  const source = fs.readFileSync(kit+'/src/'+file+'.rv','utf8')
  const expected = icons.map(icon => renderToStaticMarkup(React.createElement(icon))).join('')
  for (const pattern of [/viewBox="[^"]+"/g, /<path[^>]*><\/path>/g]) {
    const paths = source.match(pattern)
    assert.equal(paths?.length,icons.length)
    assert.deepEqual(paths,expected.match(pattern))
  }
}
