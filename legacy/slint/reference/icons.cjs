const fs=require('node:fs'),path=require('node:path');
const icons=require('@fluentui/react-icons'),React=require('react'),{renderToStaticMarkup}=require('react-dom/server');
const names=Object.keys(icons).filter(k=>/^[A-Z][a-zA-Z0-9]+\d+(Regular|Filled|Color)$/.test(k)).sort();
const root=path.resolve(__dirname,'..'),folder=path.join(root,'icons/fluent');
fs.mkdirSync(folder,{recursive:true});
fs.writeFileSync(path.join(root,'catalog/icons.json'),JSON.stringify(names,null,1)+'\n');
for(const name of process.argv.slice(2)){
 if(!names.includes(name) && !["CheckmarkFilled","ProhibitedFilled","InfoFilled","WarningFilled","DiamondDismissFilled","CheckmarkCircleFilled","DismissRegular","HomeRegular","ChevronRightRegular","ChevronDownRegular","ChevronLeftRegular","ArrowUpRegular","ArrowDownRegular","DocumentRegular"].includes(name))throw Error('Unknown sized icon: '+name);
 const svg=renderToStaticMarkup(React.createElement(icons[name])).replace(/ (?:aria-hidden|class|data-fui-icon)="[^"]*"/g,'');
 if(!svg.startsWith('<svg')||!svg.endsWith('</svg>'))throw Error('Unexpected icon markup '+name);
 fs.writeFileSync(path.join(folder,name+'.svg'),svg.replace(/(width|height)="1em"/g,'$1="20"')+'\n');
}
console.log(names.length,'sized icons indexed;',process.argv.length-2,'materialized');
