const assert=require('node:assert/strict'),path=require('node:path'),slint=require('slint-ui');
const compile=require('../tools/provider.cjs');
const src=compile(`
import { RTextArea } from "../base/inputs.slint";
import { RFieldContextProvider as Context,RField,RInput,ValidationState } from "../base/field.slint";
export component FieldProbe inherits Window {
 in property <bool> warning;
 in property <string> name;
 Context {
  size:large; label:root.name; required:true; message:"Check"; hint:"Hint";
  validation:root.warning ? ValidationState.warning : ValidationState.error;
  Rectangle { outer := RInput {} }
  RField { label:"Nested"; size:small; nested := RInput {} }
  explicit := RInput { label:"Manual"; required:false; invalid:false; description:"Override"; size:medium; }
  last := RInput {}
  notes := RTextArea {}
 }
 outside := RInput {}
 out property <string> inherited:outer.label + "/" + outer.description;
 out property <bool> valid:outer.required && outer.invalid != root.warning && outer.size==large &&
  nested.label=="Nested" && !nested.required && !nested.invalid && nested.size==small &&
  explicit.label=="Manual" && !explicit.invalid && !explicit.required && explicit.description=="Override" && explicit.size==medium &&
  notes.label==root.name && notes.required && notes.size==large && notes.invalid==outer.invalid &&
  last.label==root.name && last.required && last.size==large && last.invalid==outer.invalid &&
  outside.label=="" && !outside.invalid && !outside.required && outside.size==medium;
}`);
const demo=slint.loadSource(src,path.resolve(__dirname,'field-probe.slint'),{style:'fluent',quiet:true});
const w=new demo.FieldProbe();
for(const name of ['Name','Address','名称'])for(const warning of [false,true]){
 w.name=name;w.warning=warning;assert.equal(w.inherited,name+'/Check Hint');assert(w.valid);
}
console.log('Field context inheritance, nesting, overrides and isolation passed');

const fs=require('node:fs');
const dir=path.resolve(__dirname,'../.local/field-relay');
fs.mkdirSync(dir,{recursive:true});
const file=path.join(dir,'test.slint');
fs.writeFileSync(file+'.in',`
import { RField,FieldSize } from "../../base/field.slint";
import { FormControl as Leaf } from "../../gallery/field-control.slint";
component Middle inherits Rectangle {
 in property <int> kind;
 leaf := Leaf { kind:root.kind; }
 out property <bool> required:leaf.required;
 out property <bool> invalid:leaf.invalid;
 out property <string> caption:leaf.caption;
 out property <string> help:leaf.help;
 out property <length> extent:leaf.extent;
}
export component Relay inherits Window {
 in property <int> kind;
 in property <int> scale;
 in property <bool> error;
 RField {
  size:[FieldSize.small,FieldSize.medium,FieldSize.large][root.scale];
  label:"Project"; hint:"Hint"; required:root.error; message:root.error ? "Required" : "";
  nested := Middle { kind:root.kind; }
 }
 out property <string> caption:nested.caption;
 out property <string> help:nested.help;
 out property <bool> invalid:nested.invalid;
 out property <bool> required:nested.required;
 out property <length> extent:nested.extent;
}`);
compile.build(file+'.in');
const relay=new (slint.loadFile(file,{style:'fluent',quiet:true}).Relay)();
for(const scale of [0,1,2])for(const kind of [0,1,2])for(const error of [false,true]){
 relay.scale=scale;relay.kind=kind;relay.error=error;
 assert.equal(relay.required,error);assert.equal(relay.invalid,error);
 assert.equal(relay.caption,'Project');assert.equal(relay.help,error?'Required Hint':'Hint');
 assert.equal(relay.extent,kind===1?32:[24,32,40][scale],JSON.stringify({scale,kind,error}));
}
console.log('18 cross-file field transitions passed');
