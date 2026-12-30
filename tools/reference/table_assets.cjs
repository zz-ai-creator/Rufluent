// Verify the pinned Fluent UI System Icons used by the sortable column header.
const fs=require('node:fs')
const assert=require('node:assert/strict')
const React=require('react')
const {renderToStaticMarkup}=require('react-dom/server')
const icons=require('@fluentui/react-icons')
const kit=process.argv[2]||'../../crates/rufluent'
assert.equal(require('./node_modules/@fluentui/react-icons/package.json').version,'2.0.344')
assert.equal(require('./node_modules/@fluentui/react-components/package.json').version,'9.75.0')
assert.match(fs.readFileSync(kit+'/licenses/fluent-icons.txt','utf8'),/MIT License/)
const source=fs.readFileSync(kit+'/src/lib.rs','utf8')
for(const header of ['RTableHeaderCell','RDataGridHeaderCell']){
  const view=fs.readFileSync(kit+'/src/'+header+'.rv','utf8')
  assert(view.includes('viewBox="0 0 20 20"') && view.includes('crate::table_sort_icon('),header)
}
const hook=fs.readFileSync('node_modules/@fluentui/react-table/lib/components/TableHeaderCell/useTableHeaderCell.js','utf8')
for(const name of ['ArrowUpRegular','ArrowDownRegular']){
  assert(hook.includes(name))
  const svg=renderToStaticMarkup(React.createElement(icons[name]))
  const paths=[...svg.matchAll(/<path d="([^"]+)"/g)]
  assert.equal(paths.length,1)
  assert(svg.includes('viewBox="0 0 20 20"'))
  assert(source.includes('"'+paths[0][1]+'"'),name)
}
const checkbox=fs.readFileSync(kit+'/src/RCheckbox.rv','utf8')
for(const size of [12,16]){
  const name='Square'+size+'Filled'
  const svg=renderToStaticMarkup(React.createElement(icons[name]))
  const path=svg.match(/<path d="([^"]+)"/)[1]
  assert(checkbox.includes('viewBox="0 0 '+size+' '+size+'"><path fill="currentColor" d="'+path+'"'),name)
}
console.log('Verified both sort arrows and mixed checkbox icons')
