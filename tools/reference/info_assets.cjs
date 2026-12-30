// Verify the pinned Fluent UI System Icons used by the InfoButton.
const fs=require('node:fs')
const assert=require('node:assert/strict')
const React=require('react')
const {renderToStaticMarkup}=require('react-dom/server')
const icons=require('@fluentui/react-icons')
const kit=process.argv[2]||'../../crates/rufluent'
assert.equal(require('./node_modules/@fluentui/react-icons/package.json').version,'2.0.344')
assert.equal(require('./node_modules/@fluentui/react-components/package.json').version,'9.75.0')
assert.match(fs.readFileSync(kit+'/licenses/fluent-icons.txt','utf8'),/MIT License/)
const source=fs.readFileSync(kit+'/src/RInfoButton.rv','utf8')
const hook=fs.readFileSync('node_modules/@fluentui/react-infolabel/lib/components/InfoButton/DefaultInfoButtonIcons.js','utf8')
for(const size of [12,16,20]){
  const view='viewBox="0 0 '+size+' '+size+'"'
  const matches=source.split(view).slice(1).map(x=>x.split('</svg>')[0])
  assert.equal(matches.length,2)
  for(const [index,kind] of ['Regular','Filled'].entries()){
    const name='Info'+size+kind
    assert(hook.includes(name))
    const svg=renderToStaticMarkup(React.createElement(icons[name]))
    assert(svg.includes(view))
    assert.equal(matches[index].slice(1),svg.slice(svg.indexOf('<path'),svg.indexOf('</svg>')),name)
  }
}
