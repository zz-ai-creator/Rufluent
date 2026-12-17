import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,Toolbar,ToolbarButton,ToolbarDivider} from '@fluentui/react-components';
const root=createRoot(document.getElementById('root'));
function Demo({rtl,vertical}){
 const [order,set]=React.useState('ab-dce');
 window.update=set;
 return <FluentProvider dir={rtl?'rtl':'ltr'} theme={webLightTheme}>
   <Toolbar aria-label="Commands" vertical={vertical}>
     {Array.from(order,v=>v==='-'?<ToolbarDivider key={v}/>:
       <ToolbarButton key={v} data-id={v} disabled={v==='d'} disabledFocusable={v==='f'}
          onClick={()=>window.log+=v}>{v}</ToolbarButton>)}
   </Toolbar>
 </FluentProvider>
}
window.log='';
window.show=o=>root.render(<Demo {...o}/>);
