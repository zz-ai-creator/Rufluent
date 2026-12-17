import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {FluentProvider,webLightTheme,Accordion,AccordionItem,AccordionHeader,AccordionPanel} from '@fluentui/react-components';
const root=createRoot(document.getElementById('root'));
function Example({values,initial,multiple,collapsible,controlled,accept}){
 const [opened,setOpened]=React.useState(initial);
 return <FluentProvider theme={webLightTheme}>
 <Accordion multiple={multiple} collapsible={collapsible}
 {...(controlled?{openItems:opened}:{defaultOpenItems:initial})}
 onToggle={(_,d)=>{
  events.push([d.value,d.openItems]);
  if(accept&&d.value!=='A')setOpened(d.openItems);
 }}>
 {values.map(v=><AccordionItem key={v} value={v} disabled={v==='locked'}>
 <AccordionHeader>{v}</AccordionHeader>
 <AccordionPanel>{v}</AccordionPanel>
 </AccordionItem>)}
 </Accordion></FluentProvider>;
}
window.show=props=>{
 window.events=[];
 flushSync(()=>root.render(<Example key={props.id} {...props}/>));
};
window.next=i=>{
 const all=[...document.querySelectorAll('button')];
 all[i].click();
};
