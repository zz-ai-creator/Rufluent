import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {FluentProvider,webLightTheme,webDarkTheme,Accordion,AccordionItem,AccordionHeader,AccordionPanel} from '@fluentui/react-components';
import {Save20Regular} from '@fluentui/react-icons';
const root=createRoot(document.getElementById('root'));
window.show=({dark,rtl,multiple,collapsible,circular,controlled=false,linear=false})=>{
 window.events=[];
 flushSync(()=>root.render(<FluentProvider dir={rtl?'rtl':'ltr'} theme={dark?webDarkTheme:webLightTheme} style={{height:320}}>
 <Accordion style={{position:'absolute',left:20,top:20,width:360}} multiple={multiple} collapsible={collapsible}
 navigation={linear?'linear':circular?'circular':undefined} {...(controlled?{openItems:['a']}:{defaultOpenItems:['a']})}
 onToggle={(_,d)=>events.push(d.value+d.openItems.join(''))}>
 {['General','Locked','Files','Advanced'].map((name,i)=>
 <AccordionItem value={'abcd'[i]} key={name} disabled={i===1}>
 <AccordionHeader aria-label={name} size={['small','medium','large','extra-large'][i]}
 icon={i===1||i===2?<Save20Regular/>:undefined} expandIconPosition={i>=2?'end':'start'}>{name}</AccordionHeader>
 <AccordionPanel>{['Settings','Read only','Workspace','Options'][i]}</AccordionPanel>
 </AccordionItem>)}
 </Accordion></FluentProvider>));
};
