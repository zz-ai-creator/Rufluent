const vmUtf8=require('../tools/utf8.cjs');
const fs=require('node:fs'),path=require('node:path');
const repo=path.resolve(__dirname,'..'),out=process.argv[2]?path.dirname(path.resolve(process.argv[2])):path.join(repo,'.local/fluent');
const deps=process.env.FLUENT_MODULES||path.join(__dirname,'node_modules');
const pkg=vmUtf8.json(require('node:path').resolve(__dirname,'./package.json'));
fs.mkdirSync(out,{recursive:true});
for(const [k,v] of Object.entries({...pkg.dependencies,esbuild:pkg.devDependencies.esbuild})){
 if(vmUtf8.json(path.join(deps,k,'package.json')).version!==v)throw Error(k+' should be '+v)
}
require('./tokens.cjs')(deps,repo,out);
const images=process.argv[2]?vmUtf8.json(path.resolve(process.argv[2])):{};
const result=require(path.join(deps,'esbuild')).buildSync({entryPoints:[path.join(__dirname,'page.jsx')],nodePaths:[deps],bundle:true,write:false,minify:true,legalComments:'inline',define:{'process.env.NODE_ENV':'"production"'}});
const html='<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Rufluent · Fluent React v9</title><body style="margin:0"><div id="root"></div><script>const captures='+JSON.stringify(images)+';'+result.outputFiles[0].text.replace(/<\/script/gi,'<\\/script')+'</script></body></html>';
fs.writeFileSync(path.join(out,'fluent.html'),html);
console.log('Compiled',html.length,'bytes');
