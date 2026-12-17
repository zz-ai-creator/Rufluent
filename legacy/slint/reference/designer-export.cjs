const vmUtf8=require('../tools/utf8.cjs');
const fs=require('node:fs'),path=require('node:path');
// Use the pinned TSX templates verbatim without a browser, DOM or React context.
function section(file,start,end){
 const src=vmUtf8.read(path.join(__dirname,'vendor/components/Export',file+'.tsx'));
 const i=src.indexOf(start),j=src.indexOf(end,i);
 if(i<0||j<i)throw Error('Review changed upstream template: '+file);
 return src.slice(i,j);
}
exports.source=[
 "import dedent from 'dedent';",
 "import {getParameters} from 'codesandbox-import-utils/lib/api/define';",
 "import {getBrandValues,objectToString} from './vendor/utils/toString';",
 "import {createLightTheme,createDarkTheme} from '@fluentui/react-components';",
 section('ExportLink','const defaultFileToPreview','export const ExportLink'),
 'export function serialize(themeName,brand,lightThemeOverrides,darkThemeOverrides){',
 section('ExportPanel','const codeValue','const exportedValue'),
 section('ExportLink','const content =','const link ='),
 section('ExportLink','const codeSandboxParameters','}, [content').replace('return `https:', 'const url = `https:'),
 'return {codeValue,jsonLightValue,jsonDarkValue,url};}'
].join('\n').replace(/darkTheme\.(colorBrandForeground[12]) = (.+?);/g,
 // Explicit overrides must survive the two default dark assignments.
 (_,key,value)=>'darkTheme.'+key+' = '+value.replace(/\[([0-9]+)\]/,(_,n)=>
   '[${Object.keys(brand).find(k=>brand[k]===darkThemeOverrides.'+key+')||'+n+'}]')+';');
const ts=require('typescript');
exports.identifier=value=>{
 const id=value.trim().replace(/(?:^\w|[A-Z]|\b\w)/g,(s,i)=>i?s.toUpperCase():s.toLowerCase()).replace(/[^A-Za-z0-9]/g,'');
 if(!id)return 'myNewTheme';
 const token=ts.stringToToken(id);
 return /^\d/.test(id)||token!==undefined||['lightTheme','darkTheme','createLightTheme','createDarkTheme','eval','arguments','document'].includes(id)?'brand'+id:id;
};
