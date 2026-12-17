const vmUtf8=require('../tools/utf8.cjs');
const ts=require('typescript'),path=require('path'),fs=require('fs'),assert=require('assert/strict');
const react=require('@fluentui/react-components');
const root=path.resolve(__dirname,'..'),dir=path.join(root,'catalog');
const entry=path.join(__dirname,'node_modules/@fluentui/react-components/dist/index.d.ts');
const pkg=vmUtf8.json(require('node:path').resolve(__dirname,'./node_modules/@fluentui/react-components/package.json'));
assert.equal(pkg.version,vmUtf8.json(require('node:path').resolve(__dirname,'./package.json')).dependencies[pkg.name]);
const program=ts.createProgram([entry],{target:ts.ScriptTarget.ESNext,moduleResolution:ts.ModuleResolutionKind.Node10,strict:true,skipLibCheck:true,types:[]});
const checker=program.getTypeChecker(),file=program.getSourceFile(entry);
const symbols=new Map(checker.getExportsOfModule(checker.getSymbolAtLocation(file)).map(s=>[s.name,s]));
const origin=s=>s.flags & ts.SymbolFlags.Alias?checker.getAliasedSymbol(s):s;
const location=s=>s.valueDeclaration||s.declarations?.[0]||file;
const typeOf=s=>checker.getTypeOfSymbolAtLocation(s,location(s));
const printable=t=>checker.typeToString(t,undefined,ts.TypeFormatFlags.NoTruncation|ts.TypeFormatFlags.UseAliasDefinedOutsideCurrentScope);
const host=new Map(),components=[];
const names=Object.keys(react).sort();
for(const name of names.filter(n=>/^[A-Z]/.test(n)&&typeof react[n]!=='string')){
 const sym=origin(symbols.get(name)),type=typeOf(sym);
 const params=(type.getCallSignatures()[0]||type.getConstructSignatures()[0])?.parameters;
 const named=symbols.get(name+'Props');
 const props=params?.length?typeOf(params[0]):named?checker.getDeclaredTypeOfSymbol(origin(named)):null;
 const properties={},inherited=[];
 for(const prop of props?.getProperties()||[]){
  const t=checker.getTypeOfSymbolAtLocation(prop,location(sym));
  const spec={type:printable(t),required:!(prop.flags&ts.SymbolFlags.Optional)};
  const src=location(prop).getSourceFile().fileName;
  if(src.includes('/@types/react/')||src.includes('/lib.dom.')){
   const id=prop.name+'|'+spec.type+'|'+spec.required;
   if(!host.has(id))host.set(id,{id:host.size,name:prop.name,...spec});
   inherited.push(host.get(id).id);
  }else properties[prop.name]=spec;
 }
 const source=location(sym).getSourceFile().fileName.split('node_modules/').pop().split('/').slice(0,2).join('/');
 components.push({name,source,role:/Provider$/.test(name)?'provider':params?'component':'runtime',signature:printable(type),properties,inherited});
}
const dst=path.join(dir,'react-v9.json');
const payload={package:pkg.name,version:pkg.version,exports:names,hostProperties:[...host.values()],components};
const raw=JSON.stringify(payload,null,1)+'\n';
assert(!raw.includes(__dirname.replaceAll('\\','/')),'absolute local path leaked');
if(process.argv.includes('--check'))assert.equal(vmUtf8.read(dst)===raw,true,'Update catalog after reviewing the dependency change');
else fs.writeFileSync(dst,raw);
console.log(components.length,'entries',components.filter(c=>c.role==='provider').length,'providers',components.filter(c=>c.role==='runtime').map(c=>c.name),'no props:',components.filter(c=>!Object.keys(c.properties).length&&!c.inherited.length).map(c=>c.name));
console.log('Button',Object.keys(components.find(c=>c.name==='Button').properties).slice(0,18),'bytes',raw.length)
