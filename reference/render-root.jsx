import React from 'react';
import {SSRProvider,RendererProvider,IdPrefixProvider,useId,useIsSSR,FluentProvider,Button,Input,Field,webLightTheme,webDarkTheme} from '@fluentui/react-components';

function Identity({prefix,provided,name}){
 const id=useId(prefix,provided);
 return <span data-name={name} id={id}>{id}</span>;
}
export function IdSamples({scope,overrideId}){
 return <IdPrefixProvider value={scope}>
  <Identity name="Workspace"/>
  <IdPrefixProvider value="panel-">
   <Identity name="Panel" prefix="field-"/>
   <Identity name="Explicit" provided={overrideId}/>
  </IdPrefixProvider>
  <Identity name="Custom" prefix=""/>
 </IdPrefixProvider>;
}
function Form({initialDark}){
 const ssr=useIsSSR();
 const [dark,setDark]=React.useState(initialDark);
 const [value,setValue]=React.useState('Design');
 const [saved,setSaved]=React.useState('');
 const heading=useId('heading-');
 return <FluentProvider theme={dark?webDarkTheme:webLightTheme} style={{padding:28,minHeight:264}}>
  <section aria-labelledby={heading} data-status={ssr?'server':'ready'} style={{maxWidth:420}}>
   <h2 id={heading} style={{margin:'0 0 20px'}}>Workspace</h2>
   <Field label="Project name" required>
    <Input value={value} onChange={(_,data)=>setValue(data.value)}/>
   </Field>
   <div style={{display:'flex',gap:8,marginTop:20}}>
    <Button appearance="primary" onClick={()=>setSaved(value)}>Save</Button>
    <Button onClick={()=>setDark(v=>!v)}>{dark?'Light theme':'Dark theme'}</Button>
   </div>
   <p role="status">{saved?'Saved '+saved:''}</p>
  </section>
 </FluentProvider>;
}
export function ReferenceRoot({renderer,targetDocument,scope,initialDark}){
 return <RendererProvider renderer={renderer} targetDocument={targetDocument}>
  <SSRProvider><IdPrefixProvider value={scope}><Form initialDark={initialDark}/></IdPrefixProvider></SSRProvider>
 </RendererProvider>;
}
