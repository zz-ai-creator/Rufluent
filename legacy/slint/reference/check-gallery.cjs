// Compile in memory. Never show a window or take keyboard focus.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const slint = require('slint-ui');
const root = path.resolve(__dirname, '..');
const options = {style:'fluent', quiet:true};
const read = file => fs.readFileSync(path.join(root,file),'utf8');
let count = 0;
for (const dir of ['base','tokens','icons','host']) {
  for (const file of fs.readdirSync(path.join(root,dir)).filter(f=>f.endsWith('.slint'))) {
    for (const [,name] of read(dir+'/'+file).matchAll(/^\s*(?:export )?component\s+(\w+)/gm)) {
      assert.match(name,/^R[A-Z]/,file+' '+name);
      count++;
    }
  }
}
for (const file of ['README.md','README.zh-CN.md','docs/locale.md','docs/locale.zh-CN.md']) {
  const demo = read(file).split('```slint')[1].split('```')[0];
  slint.loadSource(demo,path.join(root,'demo.slint'),options);
}
const files = fs.readdirSync(path.join(root,'gallery')).filter(f=>f.endsWith('.slint'));
assert.ok(files.length && count);
for(const file of files) slint.loadFile(path.join(root,'gallery',file),options);
console.log(count,'component names, README and locale demos and',files.length,'Gallery files compiled');
