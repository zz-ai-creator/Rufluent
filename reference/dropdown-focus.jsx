import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {FluentProvider,Dropdown,Combobox,Option} from '@fluentui/react-components';
import {themes} from './gallery-themes.js';
const root=createRoot(document.getElementById('root'));
window.show=({scheme,editable})=>{const Control=editable?Combobox:Dropdown;flushSync(()=>root.render(<div style={{background:themes[scheme].colorNeutralBackground1,height:192}}>
 {Array.from({length:6},(_,i)=><FluentProvider key={i} theme={themes[scheme]} dir={i%2?'rtl':'ltr'}
 style={{position:'absolute',left:i%2*280+20,top:Math.floor(i/2)*64,height:64,display:'flex',alignItems:'center'}}>
 <Control style={{width:250}} size={['small','medium','large'][Math.floor(i/2)]} defaultValue="Review" clearable defaultSelectedOptions={['Review']}>
 <Option>Review</Option></Control></FluentProvider>)}
</div>));};
