// Exercise literal-generated models after runtime assignments.
const assert=require('node:assert/strict'), path=require('node:path'), fs=require('node:fs');
const compile=require('../tools/provider.cjs'), slint=require('slint-ui');
const dir=path.resolve(__dirname,'../.local/text-live-hints');
fs.mkdirSync(dir,{recursive:true});
const fields=[
 ['line','text','font','Design 设计 2026','New'],
 ['card','name','primary','姓名 Alice','Alice'],
 ['card','secondary-text','secondary','设计 Design','Designer'],
 ['card','tertiary-text','tertiary','文档 Docs','Docs'],
 ['card','quaternary-text','quaternary','同步 Sync','Sync'],
 ['named','primary-text','primary','项目 Alpha','Alpha']
];
function fixture(mode){
 const props=id=>fields.filter(f=>f[0]===id).map(([,key,,original,next])=>
    key+':'+JSON.stringify(mode==='clean'?next:original)+';').join(' ');
 const assign=index=>fields.map(f=>f[0]+'.'+f[1]+'='+JSON.stringify(f[index])+';').join(' ');
 const observe=fields.map(([id,,prefix])=>id+'.'+prefix+'-runs.length + '+id+'.'+prefix+'-flow.length').join(' + ');
 const source=compile(`
 import { RAvatar, RAvatarDefaults } from "../../base/avatar.slint";
 export { RAvatarDefaults }
 import { RBody1 } from "../../base/typography.slint";
 import { RPersona } from "../../base/persona.slint";
 export component LiveHints inherits Window {
   width:300px; height:240px; background:white;
   line := RBody1 { x:8px; y:0px; width:68px; height:self.preferred-height; lang:"zh-CN"; ${props('line')} }
   card := RPersona { x:8px; y:68px; width:284px; height:self.preferred-height; lang:"zh-CN"; presence-only:true; ${props('card')} }
   named := RPersona { x:8px; y:176px; width:284px; height:self.preferred-height; lang:"zh-CN"; presence-only:true; name:"Hidden 隐藏"; ${props('named')} }
   avatar := RAvatar { tone:colorful; x:220px; y:8px; name:card.name; size:32; }
   in property <string> identity: "member-1";
   stable := RPersona { x:170px; y:100px; width:120px; height:44px; name:card.name; tone:colorful; id-for-color:root.identity; }
   out property <int> stable-palette: stable.color-slot;
   out property <int> palette: avatar.color-slot;
   out property <string> avatar-letters: avatar.initials;
   out property <string> persona-letters: card.initials;
   out property <int> hints: line.flow-boxes.length + ${observe};
   out property <string> label: line.accessible-label;
   public function change() { ${assign(4)} }
   public function restore() { ${assign(3)} }

 }`);
 fs.writeFileSync(path.join(dir,mode+'.slint'),source);
 return source;
}
fixture('clean');
const {LiveHints}=slint.loadSource(fixture('original'),path.join(dir,'original.slint'),{style:'fluent',quiet:true});
const ui=new LiveHints();
const initial=ui.hints;
assert.ok(initial>12);
for(let i=0;i<3;i++){
 ui.change();
 assert.equal(ui.label,'New');
 assert.equal(ui.hints,0);
 ui.restore();
 assert.equal(ui.hints,initial);
 assert.equal(ui.label,fields[0][3]);
}
console.log('Text and Persona live model invalidation passed');
