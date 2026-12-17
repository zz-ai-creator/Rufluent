import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {FluentProvider,Accordion,AccordionItem,AccordionHeader,AccordionPanel} from '@fluentui/react-components';
import {Save20Regular} from '@fluentui/react-icons';
import {themes} from './gallery-themes.js';
const root=createRoot(document.getElementById('root'));
function App({scheme,rtl}){
 const [open,set]=React.useState(['a']);
 return <FluentProvider dir={rtl?'rtl':'ltr'} theme={themes[scheme]} style={{height:400}}>
 <Accordion style={{position:'absolute',left:20,top:20,width:240}} collapsible navigation="linear"
 openItems={open} onToggle={(_,d)=>{events.push(d.value+d.openItems.join(''));if(d.value!=='c')set(d.openItems)}}>
 {['General','Locked','Files','Advanced workspace preferences and project settings'].map((name,i)=>
 <AccordionItem value={'abcd'[i]} key={name} disabled={i===1}>
 <AccordionHeader inline size={['small','medium','large','extra-large'][i]}
 icon={i===1||i===2?<Save20Regular/>:undefined} expandIconPosition={i>=2?'end':'start'}>{name}</AccordionHeader>
 <AccordionPanel>{['Settings','Read only','Workspace','Select your preferred workspace and save these settings.'][i]}</AccordionPanel>
 </AccordionItem>)}
 </Accordion></FluentProvider>;
}
window.show=o=>{window.events=[];flushSync(()=>root.render(<App {...o}/>))};
