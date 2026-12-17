const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path');
module.exports=({metafile})=>{
 const notices=new Set([vmUtf8.read(path.join(__dirname,'../licenses/microsoft-fluentui.txt'))]);
 const dirs=new Set();
 for(const file of Object.keys(metafile.inputs)){
   const pkg=file.replaceAll('\\','/').match(/^(.*node_modules\/(?:@[^/]+\/)?[^/]+)\//);
   if(pkg)dirs.add(pkg[1]);
 }
 for(const dir of [...dirs].sort()){
   const license=fs.readdirSync(dir).find(n=>/^licen[sc]e(\.(md|txt))?$/i.test(n));
   if(license)notices.add(vmUtf8.read(path.join(dir,license)));
 }
 return '<template id="third-party-notices">'+[...notices].join('\n\n').replaceAll('&','&amp;').replaceAll('<','&lt;')+'</template>';
};
