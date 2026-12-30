import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,Field,Input,Textarea,webDarkTheme,webLightTheme} from '@fluentui/react-components'
function Fields(){
  const [value,setValue]=React.useState('')
  const [orientation,setOrientation]=React.useState('vertical')
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',boxSizing:'border-box',height:'100vh',padding:16,gap:16}}>
    <Field orientation={orientation} label="Alias" required hint="Letters only"
      validationMessage={value?'':'Enter an alias'}>
      <Input placeholder="Name" value={value} onChange={(_,data)=>setValue(data.value)}/>
    </Field>
    <Field orientation={orientation} label="Code" size="small" hint="Optional" validationState="warning" validationMessage="Check code">
      <Input defaultValue="Beta"/>
    </Field>
    <Field orientation={orientation} label="Address" size="large" validationState="success" validationMessage="Verified">
      <Input defaultValue="Home"/>
    </Field>
    <Field orientation={orientation} label="Comments" hint="Two lines">
      <Textarea placeholder="Notes"/>
    </Field>
    <Field orientation={orientation} label="Reference" required><Input required={false} size="small"/></Field>
    <button type="button" onClick={()=>setOrientation(orientation==='vertical'?'horizontal':'vertical')}
      style={{position:'absolute',bottom:0,right:0,width:80,height:20,boxSizing:'border-box',
        display:'flex',alignItems:'center',justifyContent:'center',padding:0,border:'none',
        fontFamily:'Segoe UI',fontSize:12,lineHeight:'16px',background:window.dark?'#3d3d3d':'#f5f5f5',
        color:window.dark?'#ffffff':'#242424'}}><span>Rotate</span></button>
  </FluentProvider>
}
createRoot(document.body).render(<Fields/>)
