import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {FluentProvider,webLightTheme,webDarkTheme,Nav,AppItemStatic,AppItem,Hamburger} from '@fluentui/react-components';
import {Home20Regular,Save20Regular} from '@fluentui/react-icons';
const root=createRoot(document.getElementById('root'));
function Demo({dark,rtl,small}){
 return <FluentProvider theme={dark?webDarkTheme:webLightTheme} dir={rtl?'rtl':'ltr'} style={{height:320}}>
 <Nav density={small?'small':'medium'} style={{position:'absolute',top:24,left:28,width:260}}>
 <AppItem icon={<Home20Regular/>} onClick={()=>events.push('Home')}>Home</AppItem>
 <AppItemStatic icon={<Save20Regular/>}>Saved</AppItemStatic>
 <AppItem onClick={()=>events.push('Studio')}>Studio</AppItem>
 <AppItemStatic>Workspace</AppItemStatic>
 <div style={{display:'flex',gap:16,marginTop:24}}>
 {['small','medium','large'].map(s=><Hamburger key={s} aria-label={s} size={s} onClick={()=>events.push(s)}/>)}
 <Hamburger disabled aria-label="disabled" onClick={()=>events.push('disabled')}/>
 </div></Nav></FluentProvider>
}
window.show=o=>{window.events=[];flushSync(()=>root.render(<Demo {...o}/>))};
