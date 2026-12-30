const assert = require('node:assert/strict')
const {partitionAvatarGroupItems} = require('@fluentui/react-components')
assert.equal(require('./node_modules/@fluentui/react-components/package.json').version, '9.75.0')
const items = [1,2,3,4,5,6]
for (const layout of ['spread','stack']) {
  for (const [maxInlineItems, start] of [[undefined,2],[0,1],[1,0],[2,5],[5,2],[6,0],[Number.MAX_SAFE_INTEGER,0]]) {
    assert.deepEqual(partitionAvatarGroupItems({items, layout, maxInlineItems}), {
      inlineItems: items.slice(start), overflowItems: start ? items.slice(0,start) : undefined
    })
  }
}
for(let n=0;n<=items.length;n++) {
  const input=items.slice(0,n)
  assert.deepEqual(partitionAvatarGroupItems({items:input,layout:'pie',maxInlineItems:2}), {
    inlineItems:input.slice(0,3),overflowItems:n ? input : undefined
  })
}
