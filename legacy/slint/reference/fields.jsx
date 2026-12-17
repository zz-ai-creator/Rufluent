import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,webDarkTheme,Field,Input} from '@fluentui/react-components';
const root=createRoot(document.getElementById('root'));
window.edits=[];
window.show=(dark=false,appearance='outline',orientation='vertical')=>root.render(
 <FluentProvider theme={dark?webDarkTheme:webLightTheme} style={{height:600}}>
 {['small','medium','large'].map((size,i)=>['none','error','warning','success','none'].map((validationState,j)=>
 <Field key={i+'-'+j} {...{size,orientation,validationState}} label="Name" required={j===1} hint="Shown in your profile"
 validationMessage={['','Required','Check spelling','Available',''][j]} style={{position:'absolute',left:20+i*324,top:12+j*116,width:300}}>
 <Input appearance={appearance} disabled={j===4} placeholder="Enter name" defaultValue={['','','Taylor','Alex','Robin'][j]} onChange={(_,d)=>edits.push(d.value)}/>
 </Field>))}
 </FluentProvider>);
show();
