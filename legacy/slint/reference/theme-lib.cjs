const schemes=['webLightTheme','webDarkTheme','teamsLightTheme','teamsDarkTheme','teamsLightV21Theme','teamsDarkV21Theme','teamsHighContrastTheme'];
const slug=k=>k.replace(/[A-Z]/g,s=>'-'+s.toLowerCase());
function kind(k){
 if(k.startsWith('color'))return 'color';
 if(k.startsWith('fontWeight'))return 'int';
 if(k.startsWith('duration'))return 'duration';
 if(k.startsWith('curve'))return 'easing';
 if(k.startsWith('shadow')||k.startsWith('fontFamily'))return 'string';
 return 'length';
}
function literal(type,v){
 if(type==='string')return JSON.stringify(v);
 if(type==='length'&&v==='0')return '0px';
 if(type==='color'&&v.startsWith('rgba')){
  const [r,g,b,a]=v.slice(5,-1).split(',').map(Number);
  return '#'+[r,g,b,Math.round(255*a)].map(n=>n.toString(16).padStart(2,'0')).join('');
 }
 return String(v);
}
function generate(themes,scoped=false){
 const names=Object.keys(themes),keys=Object.keys(themes.webLightTheme);
 let out='// Generated from @fluentui/react-components 9.75.0. See licenses/tokens.txt.\n';
 out+='import { Palette } from "std-widgets.slint";\nexport global Fluent {\n';
 out+='    in-out property <int> scheme: -1;\n';
 out+='    out property <int> index: scheme < 0 ? (Palette.color-scheme == ColorScheme.dark || (Palette.color-scheme == ColorScheme.unknown && Palette.background.red < 128) ? 1 : 0) : min(scheme,'+(names.length-1)+');\n';
 out+='    out property <bool> dark: index == 1 || index == 3 || index == 5 || index == 6 || index == 8;\n';
 out+='    out property <[string]> names: '+JSON.stringify(names)+';\n';
 out+='    in-out property <[color]> overrides: [];\n';
 if(scoped)out='// Generated from the locked React themes. See licenses/tokens.txt.\nimport { Fluent } from "fluent.slint";\nexport global Scoped {\n';
 if(scoped){
  out+='    out property <[string]> names: '+JSON.stringify(names)+';\n';
  out+='    in-out property <string> ui-font: "";\n';
  for(const face of ['Base','Monospace','Numeric']){
   const key='fontFamily'+face;
   const cases=names.map((n,i)=>schemes.some(base=>themes[base]?.[key]===themes[n][key])?'':'index == '+i+' ? '+JSON.stringify(themes[n][key].split(',')[0].trim().replace(/^['"]|['"]$/g,''))+' : ').join('');
   out+='    pure public function face-'+face.toLowerCase()+'(index:int, fallback:string) -> string { return '+(face==='Base'?'ui-font != "" ? ui-font : ':'')+cases+'fallback; }\n';
  }
 }
 let colorIndex=0;
 function prop(k,t,values){
  const alternatives=new Map();
  values.forEach((v,i)=>{if(!alternatives.has(v))alternatives.set(v,[]);alternatives.get(v).push(i)});
  const parts=[...alternatives].sort((a,b)=>a[1].length-b[1].length);
  const expr=parts.map(([v,indices],i)=>i===parts.length-1?v:'('+indices.map(n=>'index == '+n).join(' || ')+') ? '+v+' : ').join('');
  if(scoped){
   const name=slug(k);
   out+='    pure public function '+name+'(index:int) -> '+t+' { return index < 0 || index >= '+names.length+' ? Fluent.'+name+' : '+expr+'; }\n';
   return;
  }
  const prefix=k.startsWith('color')?'overrides.length > '+colorIndex+' ? overrides['+(colorIndex++)+'] : ':'';
  out+='    out property <'+t+'> '+slug(k)+': '+prefix+expr+';\n';
 }
 for(const key of keys){
  const t=kind(key),values=names.map(n=>themes[n][key]);
  prop(key,t,values.map(v=>literal(t,v)));
  if(key.startsWith('shadow')){
   const layers=values.map(s=>[...s.matchAll(/0 (\d+)(?:px)? (\d+)px (rgba\([^)]+\))/g)]);
   if(layers.some(v=>v.length!==2))throw Error('Unexpected shadow '+key);
   for(let i=0;i<2;i++){
    prop(key+'Y'+i,'length',layers.map(l=>l[i][1]+'px'));
    prop(key+'Blur'+i,'length',layers.map(l=>l[i][2]+'px'));
    prop(key+'Color'+i,'color',layers.map(l=>literal('color',l[i][3])));
   }
  }
 }
 return out+'}\n';
}
module.exports={generate,schemes,slug,kind,literal};
