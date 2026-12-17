import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,Card,CardHeader,CardFooter,CardPreview,Button} from '@fluentui/react-components';
import {Save20Regular} from '@fluentui/react-icons';
import src from '../gallery/landscape.svg';
const root=createRoot(document.getElementById('root'));
import variants from '../tokens/variants.json';


const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
window.show=async ({scheme,dark,rtl})=>{
 window.events=[];
 flushSync(()=>root.render(<FluentProvider dir={rtl?'rtl':'ltr'} theme={scheme>=0?themes[scheme]:dark?webDarkTheme:webLightTheme} style={{height:600}}>
 {Array.from({length:12},(_,i)=>{
 const j=Math.floor(i/4), col=i%4;
 return <Card key={i} aria-label={'Card '+i} size={['small','medium','large'][j]}
 appearance={['filled','filled-alternative','outline','subtle'][col]} orientation={j===1?'horizontal':'vertical'}
 style={{position:'absolute',top:20+200*j,left:16+240*col,width:208}}
 disabled={i===7} defaultSelected={j===2} onSelectionChange={(_,d)=>events.push(''+i+(d.selected?'Y':'N'))}>
 <CardPreview style={j===1?{width:60,height:80}:{height:62}}><img src={src} style={{objectFit:'cover'}} alt="Lake"/></CardPreview>
 <CardHeader image={j===1?undefined:<Save20Regular/>} header={<span>Project</span>} description={<span>Saved</span>}/>
 {j!==1&&<CardFooter action={<span>Local</span>}>
 <Button size="small" onClick={e=>{e.stopPropagation();events.push('O'+i)}}>Open</Button>
 </CardFooter>}
 </Card>})}
 </FluentProvider>));
 await Promise.all([...document.images].map(el=>el.decode()));
 return [...document.querySelectorAll('.fui-Card')].map(el=>[el,...el.querySelectorAll('.fui-CardPreview,.fui-CardHeader,.fui-CardFooter,button,.fui-CardFooter__action')].map(n=>{
 const {x,y,width,height}=n.getBoundingClientRect();return [n.classList[0],x,y,width,height];
 }));
};
