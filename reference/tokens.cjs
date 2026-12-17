const vmUtf8=require('../tools/utf8.cjs');
const path=require('node:path'),fs=require('node:fs');
module.exports=function check(deps,repo,out){
 const {webLightTheme,webDarkTheme}=require(path.join(deps,'@fluentui/react-components'));
 const map=vmUtf8.json(require('node:path').resolve(__dirname,'../tokens/aliases.json'));
 const {slug}=require('./theme-lib.cjs');
 const themes=vmUtf8.json(require('node:path').resolve(__dirname,'../catalog/themes.json')).themes;
 const source=vmUtf8.read(path.join(repo,'tokens/theme.slint'));
 const entries=Object.fromEntries([...source.matchAll(/out property <(?:color|length|int)> ([\w-]+): ([^;]+);/g)].map(m=>[m[1],m[2]]));
 const rows=['slint,fluent,light,dark'];
 for(const [name,key] of Object.entries(map)){
   const values=[webLightTheme[key],webDarkTheme[key]];
   const raw=entries[name];
   const expected='F.'+slug(key);
   if(values[0]!==themes.webLightTheme[key]||values[1]!==themes.webDarkTheme[key]||raw!==expected)throw Error(name+' should match '+key+' ('+expected+'), saw '+raw);
   rows.push([name,key,...values].join(','));
 }
 fs.writeFileSync(path.join(out,'tokens.csv'),rows.join('\n'));
 console.log(rows.length-1,'Fluent token pairs matched');
};
