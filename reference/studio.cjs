const fs=require('fs'),path=require('path');
const out=path.join(__dirname,'../.local');
fs.mkdirSync(out,{recursive:true});
const result=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'theme-studio.jsx')],bundle:true,metafile:true,write:false,minify:true,legalComments:'inline',define:{'process.env.NODE_ENV':'"production"'}});
const js=result.outputFiles[0].text;
const html='<!doctype html><html lang="en"><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Rufluent · Theme</title><body><div id="root"></div><script>'+js.replace(/<\/script/gi,'<\\/script')+'</script>'+require('./notices.cjs')(result)+'</body></html>';
fs.writeFileSync(path.join(out,'theme.html'),html);
