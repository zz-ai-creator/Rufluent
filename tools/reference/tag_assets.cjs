// Verify the pinned Fluent UI System Icons used by the tag dismissal buttons.
const fs=require('node:fs')
const assert=require('node:assert/strict')
const React=require('react')
const {renderToStaticMarkup}=require('react-dom/server')
const icons=require('@fluentui/react-icons')
const kit=process.argv[2]||'../../crates/rufluent'
assert.equal(require('./node_modules/@fluentui/react-icons/package.json').version,'2.0.344')
assert.equal(require('./node_modules/@fluentui/react-components/package.json').version,'9.75.0')
assert.match(fs.readFileSync(kit+'/licenses/fluent-icons.txt','utf8'),/MIT License/)
const source=fs.readFileSync(kit+'/src/TagDismissIcon.rv','utf8')
for(const part of ['Tag','InteractionTagSecondary']){
  const hook=fs.readFileSync('node_modules/@fluentui/react-tags/lib/components/'+part+'/use'+part+'.js','utf8')
  assert(hook.includes('DismissRegular'))
}
const svg=renderToStaticMarkup(React.createElement(icons.DismissRegular))
const paths=[...svg.matchAll(/<path d="([^"]+)"/g)]
assert.equal(paths.length,1)
assert(svg.includes('viewBox="0 0 20 20"') && source.includes('viewBox="0 0 20 20"'))
assert(source.includes('"'+paths[0][1]+'"'))
