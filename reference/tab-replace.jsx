import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {FluentProvider,webLightTheme,Tab,TabList} from '@fluentui/react-components';
const root=createRoot(document.getElementById('root'));
function Demo({order,disabled,auto,rtl,vertical,controlled}){
 const [value,set]=React.useState('B');
 return <FluentProvider theme={webLightTheme} dir={rtl?'rtl':'ltr'}>
   <TabList aria-label="Pages" vertical={vertical} selectTabOnFocus={auto}
    {...(controlled?{selectedValue:value}:{defaultSelectedValue:'B'})}
    onTabSelect={(_,d)=>{window.events.push(d.value);set(d.value)}}>
    {Array.from(order,v=><Tab data-key={v} key={v} value={v} disabled={v===disabled}>{v}</Tab>)}
   </TabList>
 </FluentProvider>
}
window.show=o=>flushSync(()=>root.render(<Demo {...o}/>));
window.events=[];
