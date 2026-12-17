import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,Card,CardHeader,CardFooter,CardPreview,Button} from '@fluentui/react-components';
import {DismissRegular,Save20Regular} from '@fluentui/react-icons';
import src from '../gallery/landscape.svg';
const root=createRoot(document.getElementById('root'));
import variants from '../tokens/variants.json';


const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
function Cards({scheme,dark,rtl}){
 const [selected,set]=React.useState([false,true,false]);
 return <FluentProvider theme={scheme>=0?themes[scheme]:dark?webDarkTheme:webLightTheme} dir={rtl?'rtl':'ltr'} style={{height:300}}>
 {['small','medium','large'].map((size,i)=>
 <Card key={i} size={size} aria-label={'Card '+i} style={{position:'absolute',left:16+240*i,top:20,width:208}}
 data-selected={selected[i]} selected={selected[i]} onSelectionChange={(_,d)=>{
 events.push(i+(d.selected?'Y':'N'));
 if(i!==1)set(prev=>prev.map((v,j)=>i===j?d.selected:v));
 }} floatingAction={<Button size="small" aria-label={'Dismiss '+i} icon={<DismissRegular/>}
 onClick={e=>{e.stopPropagation();events.push('D'+i)}}/>}>
 <CardPreview style={{height:80}}><img src={src} style={{objectFit:'cover'}} alt="Lake"/></CardPreview>
 <CardHeader image={<Save20Regular/>} header={<span>Project</span>} description={<span>Saved</span>}/>
 {(i!==0||selected[i])&&<div style={{height:20}}>Workspace</div>}
 {i===2&&<CardFooter action={<span>Local</span>}><Button size="small">Open</Button></CardFooter>}
 </Card>)}</FluentProvider>;
}
window.show=async o=>{
 window.events=[];
 flushSync(()=>root.render(<Cards {...o}/>));
 await Promise.all([...document.images].map(el=>el.decode()));
 return [...document.querySelectorAll('.fui-Card')].map(el=>[el,...el.querySelectorAll('.fui-CardPreview,.fui-CardHeader,.fui-CardFooter,button,.fui-Card__floatingAction')].map(n=>{
 const {x,y,width,height}=n.getBoundingClientRect();return [n.classList[0],x,y,width,height];
 }));
};
