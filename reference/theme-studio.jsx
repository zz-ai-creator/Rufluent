import {createDarkThemeWithUpdatedMapping} from './vendor/utils/getOverridableTokenBrandColors';
import React,{useMemo,useState} from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,Button,Input,Slider,Label,Switch,createLightTheme,createDarkTheme,webLightTheme,webDarkTheme,Divider,MessageBar,MessageBarBody} from '@fluentui/react-components';
import {getBrandTokensFromPalette} from './vendor/utils/getBrandTokensFromPalette';
import {generate,schemes} from './theme-lib.cjs';
import {themes,typography} from '../catalog/themes.json';
const groups={'Border Radii':'borderRadius','Colors':'color','Fonts':'font','Shadows':'shadow','Spacing':'spacing','Stroke Widths':'stroke','Typography':'type','Theme Designer':'designer','Motion':'motion'};
const css=`
*{box-sizing:border-box}body{margin:0}main{display:grid;grid-template-columns:218px minmax(0,1fr);min-height:100vh;background:var(--colorNeutralBackground2)}
aside{position:sticky;top:0;height:100vh;background:var(--colorNeutralBackground1);padding:30px 14px;border-right:1px solid var(--colorNeutralStroke2)}
aside button{display:block;width:100%;border:0;text-align:left;padding:11px 14px;margin:3px 0;background:none;color:inherit;font:inherit;border-radius:5px;cursor:pointer}
aside button:hover{background:var(--colorNeutralBackground1Hover)}aside button[aria-current=true]{background:var(--colorBrandBackground);color:var(--colorNeutralForegroundOnBrand);font-weight:600}
h1{font-size:28px;line-height:36px;margin:10px 0 16px}aside h2{margin:20px 12px 14px}.stamp{font-size:11px;letter-spacing:1.5px;color:var(--colorNeutralForeground2);padding:0 12px}
article{padding:28px 36px;max-width:1380px;width:100%}.bar,.actions{display:flex;gap:12px;align-items:center;flex-wrap:wrap}.bar{justify-content:space-between;margin-bottom:18px}
select,input[type=color]{font:inherit;color:inherit;background:var(--colorNeutralBackground1);border:1px solid var(--colorNeutralStroke1);border-radius:4px;height:34px;padding:4px 8px}
.cards{display:grid;gap:16px;grid-template-columns:repeat(auto-fit,minmax(min(268px,100%),1fr))}
.card,.panel{background:var(--colorNeutralBackground1);border:1px solid var(--colorNeutralStroke2);border-radius:8px;padding:20px;overflow-wrap:anywhere}
.card{display:flex;flex-direction:column;gap:10px}.sample{height:84px;display:grid;place-items:center;border-radius:4px;background:var(--colorNeutralBackground2)}
small,code{color:var(--colorNeutralForeground2);font-size:12px}code{white-space:normal}.panel{margin-bottom:18px}
.design{display:grid;grid-template-columns:minmax(244px,1fr) minmax(300px,2fr);gap:18px}.ramp{display:grid;grid-template-columns:repeat(8,1fr);overflow:hidden;border-radius:6px;margin:16px 0}
.ramp div{padding:12px 2px;text-align:center;font-size:12px}.swatch{width:100%;height:72px;border-radius:4px;border:1px solid var(--colorNeutralStroke2)}
.row{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:12px 0;border-bottom:1px solid var(--colorNeutralStroke2);overflow-wrap:anywhere}
.preview{background:var(--colorNeutralBackground1);padding:20px;border-radius:8px;box-shadow:var(--shadow8);margin:12px 0}
@media(max-width:900px){main{grid-template-columns:1fr}aside{position:static;height:auto;padding:10px}aside button{width:auto;display:inline-block}aside h2,.stamp{display:none}article{padding:18px}.design{grid-template-columns:1fr}}
`;
function download(file,text){
 const uri=URL.createObjectURL(new Blob([text],{type:'text/plain;charset=utf-8'}));
 const a=document.createElement('a');a.href=uri;a.download=file;a.click();setTimeout(()=>URL.revokeObjectURL(uri),2000);
}
function lum(hex){
 if(!/^#[0-9a-f]{6}$/i.test(hex))return NaN;
 const [r,g,b]=hex.slice(1).match(/../g).map(x=>parseInt(x,16)/255).map(n=>n<=0.04045?n/12.92:((n+.055)/1.055)**2.4);
 return .2126*r+.7152*g+.0722*b;
}
function contrast(a,b){let x=lum(a),y=lum(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05)}
function Sample({name,value,kind}){
 let style={},inner=null;
 if(kind==='color')return <div className="swatch" style={{background:value}}/>;
 if(kind==='borderRadius')style={width:96,height:62,borderRadius:value,background:'var(--colorBrandBackground)'};
 if(kind==='shadow')style={width:150,height:54,boxShadow:value,background:'var(--colorNeutralBackground1)',borderRadius:6};
 if(kind==='stroke')style={width:'80%',borderTop:value+' solid var(--colorNeutralForeground1)'};
 if(kind==='spacing')style={width:name.includes('Horizontal')?value:68,height:name.includes('Horizontal')?40:value,background:'var(--colorCompoundBrandBackground)'};
 if(kind==='font'){style={[name.startsWith('fontWeight')?'fontWeight':name.startsWith('fontFamily')?'fontFamily':name.startsWith('lineHeight')?'lineHeight':'fontSize']:value};inner='Aa 09';}
 if(kind==='motion')return <button className="sample" style={{color:'inherit',border:'none',cursor:'pointer'}} onClick={e=>e.currentTarget.firstChild.animate([{transform:'translateX(-60px)'},{transform:'translateX(60px)'}],{duration:name.startsWith('duration')?parseInt(value):700,easing:name.startsWith('curve')?value:'linear',iterations:2,direction:'alternate'})}><span>▶</span></button>;
 return <div className="sample"><div style={style}>{inner}</div></div>;
}
function Designer({setCustom,custom}){
 const [key,setKey]=useState('#0f6cbd'),[params,setParams]=useState({vibrancy:0,hueTorsion:0}),[filter,setFilter]=useState('Brand'),[dark,setDark]=useState(false);
 const [over,setOver]=useState([{},{}]);
 const valid=/^#[a-f0-9]{6}$/i.test(key);
 const ramp=useMemo(()=>getBrandTokensFromPalette(valid?key:'#0f6cbd',{hueTorsion:params.hueTorsion,darkCp:params.vibrancy,lightCp:params.vibrancy}),[key,params]);
 const pair=useMemo(()=>[createLightTheme(ramp),createDarkThemeWithUpdatedMapping(ramp)].map((t,i)=>({...t,...over[i]})),[ramp,over]);
 const theme=pair[+dark], bundle={...themes,customLight:pair[0],customDark:pair[1]};
 const disabled=!valid;
 function override(k,v){setOver(all=>all.map((o,i)=>i===+dark?{...o,[k]:v}:o))}
 return <><div className="design"><div className="panel"><h3>Brand color</h3>
 <div className="actions"><input aria-label="Key color" type="color" value={valid?key:'#0f6cbd'} onChange={e=>setKey(e.target.value)}/><Input aria-label="HEX" value={key} style={{width:135}} onChange={(_,d)=>setKey(d.value)}/></div>
 {!valid&&<p role="alert">Use #RRGGBB</p>}
 {Object.entries(params).map(([n,v])=><div key={n}><p><Label htmlFor={n}>{n}</Label> {v.toFixed(2)}</p><Slider id={n} min={-0.5} max={0.5} step={.01} value={v} onChange={(_,d)=>setParams({...params,[n]:d.value})}/></div>)}
 <Button onClick={()=>{setKey('#0f6cbd');setParams({vibrancy:0,hueTorsion:0});setOver([{},{}])}}>Reset colors</Button></div>
 <div><div className="ramp">{Object.entries(ramp).map(([n,c])=><div key={n} title={c} style={{background:c,color:lum(c)>.18?'black':'white'}}>{n}<br/>{c}</div>)}</div>
 <Switch label="Dark preview" checked={dark} onChange={(_,d)=>setDark(d.checked)}/>
 <FluentProvider theme={theme}><div className="preview"><h2>Rufluent Studio</h2><p>Preview with the current brand color and semantic tokens.</p><div className="actions"><Input defaultValue="Project 01"/><Button appearance="primary">Save</Button><Button>Cancel</Button></div></div></FluentProvider>
 {['colorNeutralForeground1','colorBrandForeground1','colorNeutralForegroundOnBrand'].map((n,i)=>{
 const ratio=contrast(theme[n],theme[i===2?'colorBrandBackground':'colorNeutralBackground1']);
 return <div className="row" key={n}><code>{n}</code><b>{ratio.toFixed(2)}∶1 {ratio>=4.5?'Pass':'Needs adjustment'}</b></div>})}
 </div></div>
 <div className="panel actions"><Button disabled={disabled} appearance="primary" onClick={()=>setCustom(bundle)}>Apply to all pages</Button>
 <Button disabled={disabled} onClick={()=>download('rufluent.json',JSON.stringify({key,params,ramp,light:pair[0],dark:pair[1]},null,2))}>Export JSON</Button>
 <Button disabled={disabled} onClick={()=>download('fluent.slint',generate(bundle))}>Export Slint</Button>
 <Button disabled={disabled} onClick={()=>download('theme.css',pair.map((t,i)=>(i?'[data-theme=dark]':':root')+' {\\n'+Object.entries(t).map(([k,v])=>'  --'+k+': '+v+';').join('\\n')+'\\n}').join('\\n'))}>Export CSS</Button></div>
 <div className="panel"><h3>Token overrides · {dark?'Dark':'Light'}</h3><Input aria-label="Filter overrides" value={filter} onChange={(_,d)=>setFilter(d.value)}/>
 {Object.entries(theme).filter(([k,v])=>k.startsWith('color')&&/^#[0-9a-f]{6}$/i.test(v)&&k.toLowerCase().includes(filter.toLowerCase())).map(([k,v])=><div className="row" key={k}><code>{k}</code><label>{v} <input type="color" aria-label={k} value={v} onChange={e=>override(k,e.target.value)}/></label></div>)}</div></>;
}
function Studio(){
 const [all,setAll]=useState(themes),[mode,setMode]=useState(schemes[0]),[page,setPage]=useState('Typography'),[search,setSearch]=useState('');
 const kind=groups[page],theme=all[mode];
 const entries=Object.entries(kind==='type'?typography:theme).filter(([k])=>kind==='type'||(kind==='font'?/^(font|lineHeight)/:kind==='motion'?/^(duration|curve)/:new RegExp('^'+kind)).test(k)).filter(([k])=>k.toLowerCase().includes(search.toLowerCase()));
 return <FluentProvider theme={theme}><style>{css}</style><main><aside><div className="stamp">RUFLUENT UI / 9.75.0</div><h2>Theme</h2>
 {Object.keys(groups).map(p=><button key={p} aria-current={p===page} onClick={()=>{setPage(p);setSearch('')}}>{p}</button>)}</aside>
 <article><div className="bar"><h1>{page}</h1><select aria-label="Theme" value={mode} onChange={e=>setMode(e.target.value)}>{Object.keys(all).map(n=><option key={n}>{n}</option>)}</select></div>
 <div hidden={kind!=='designer'}><Designer setCustom={v=>{setAll(v);setMode('customLight')}}/></div>
 {kind!=='designer'&&<><div className="bar"><Input placeholder="Filter tokens…" aria-label="Filter tokens" value={search} onChange={(_,d)=>setSearch(d.value)}/><span>{entries.length} items</span></div>
 <div className={kind==='type'?'panel':'cards'}>{entries.map(([k,v])=>kind==='type'?<div className="row" key={k}>
 <span style={v}>{k[0].toUpperCase()+k.slice(1)}</span><code>{Object.values(v).map(x=>theme[x.slice(6,-1)]).slice(1).join(' / ')}</code></div>:
 <div className="card" key={k}><Sample name={k} value={v} kind={kind}/><b>{k}</b><code>{String(v)}</code></div>)}</div></>}
 </article></main></FluentProvider>
}
createRoot(document.getElementById('root')).render(<Studio/>);
