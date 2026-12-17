const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
const base=path.join(__dirname,'node_modules/@fluentui/react-avatar/lib');
const js=require('esbuild').buildSync({entryPoints:[path.join(base,'utils/getInitials.js')],format:'cjs',write:false}).outputFiles[0].text;
const mod={exports:{}};new Function('module',js)(mod);
const {getInitials}=mod.exports;
const compile=require('../tools/provider.cjs');
const names=['Ada Lovelace','Grace Hopper','Alan Turing','Katherine Johnson','Márcia de Souza','林青','山田 太郎','안녕하세요','محمد','𠀀青','John (CEO) Smith','Jane [QA] Doe','123 456 ext 77','One Two Three Four','single',''];
names.push('1','12','1 ext 3 4','1 e xt 7','13X 35','1 2 x 3','1x','1text2',
 'Ada (lead','Ada [Lead} Lovelace','A   B   C','A-B C','A. Smith','ß König','𠀀 Smith',
 'A 𠀀','A 李','李 A','A B C D','A  B','A\u2003B','A\u3000B','123 x 4 5','1x2 3');
const cases=names.flatMap(name=>[16,17,32].flatMap(size=>[true,false].map(rtl=>[name,size,rtl])));
const output=require('child_process').execFileSync(path.resolve(__dirname,'../.local/avatar-host.exe'),[],{input:cases.map(x=>x.join('\t')).join('\n'),encoding:'utf8'}).split(/\r?\n/);
const upstream=vmUtf8.read(path.join(base,'components/Avatar/useAvatar.js'));
const list=upstream.split('const avatarColors = [')[1].split(']')[0].match(/[a-z-]+/g);
for(const [i,[name,size,rtl]] of cases.entries()){
 assert.equal(compile.avatarInitials(name,size<=16,rtl),getInitials(name,rtl,{firstInitialOnly:size<=16}),name);
 let hash=0;
 for(let j=0;j<name.length;j++)hash^=(name.charCodeAt(j)<<(j%8))+(name.charCodeAt(j)>>(8-j%8));
 assert.equal(compile.avatarColorSlot(name),1+hash%list.length);
 assert.deepEqual(output[i].split('\t'),[getInitials(name,rtl,{firstInitialOnly:size<=16}),list[hash%list.length]],name);
}
console.log(cases.length,'native name and color cases passed');

const source=compile(`
 import {RAvatar as Face, RAvatarGroupItem as Member, RAvatarGroup, RAvatarGroupPopover, AvatarColor} from "../base/avatar.slint";
 import {RPersona} from "../base/persona.slint";
 export component Test inherits Window {
  width: 480px; height: 360px;
  in property <bool> rtl;
  in property <int> size;
  face := Face {name:"Ada Lovelace"; size:root.size; rtl:root.rtl;}
  card := RPersona {name:"Grace Hopper"; avatar-size:root.size; rtl:root.rtl;}
  fixed := Face {name:"Grace Hopper"; initials:"GH!";}
  blank := RPersona {name:"Ada Lovelace"; initials:"";}
  group := RAvatarGroup { members:[{name:"Grace Hopper",id-for-color:"member-7"}]; }
  more := RAvatarGroupPopover {viewport-width:400px; members:[{name:"Ada Lovelace",overflow-label:"Developer"}];}
  a := Member {person:more.members[0];size:root.size;rtl:root.rtl;}
  b := Member {person:group.members[0];size:root.size;rtl:root.rtl;}
  c := Member {person:{name:"Ada Lovelace",id-for-color:"",initials:"",tone:neutral};}
  out property <string> letters:a.initials+"|"+b.initials+"|"+c.initials;
  out property <bool> valid:group.viewport-width==480px && group.viewport-height==360px && more.viewport-width==400px && more.viewport-height==360px && a.tone==AvatarColor.colorful && c.tone==AvatarColor.neutral &&
      b.id-for-color=="member-7" && c.id-for-color=="" && more.members[0].overflow-label=="Developer";
  out property <int> slot:b.color-slot;
  out property <string> value:face.initials+"|"+card.initials+"|"+fixed.initials+"|"+blank.initials;
 }`);
const {Test}=require('slint-ui').loadSource(source,path.join(__dirname,'avatar-host.slint'),{quiet:true,style:'fluent'});
const ui=new Test();
for(const size of [16,17,32])for(const rtl of [false,true]){
 Object.assign(ui,{size,rtl});
 const expected=['Ada Lovelace','Grace Hopper'].map(n=>getInitials(n,rtl,{firstInitialOnly:size<=16}));
 assert.equal(ui.letters,[...expected,''].join('|'));
 assert.ok(ui.valid);
 assert.equal(ui.slot,compile.avatarColorSlot('member-7'));
 assert.equal(ui.value,[...expected,'GH!',''].join('|'));
}
console.log('Literal avatar, group member and Persona initials, explicit overrides, size and direction passed');
