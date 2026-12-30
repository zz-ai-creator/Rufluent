import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Button,FieldContextProvider,Input,RadioGroupProvider,Radio} from '@fluentui/react-components'

function Page(){
  const [locked,toggle]=React.useReducer(v=>!v,false)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{padding:20,display:'flex',flexDirection:'column',alignItems:'flex-start',gap:12}}>
      <Button onClick={toggle}>Change mode</Button>
      <span id="title">Project name</span>
      <div id="field" style={{display:'flex'}}>
        <FieldContextProvider value={{generatedControlId:'name',labelId:'title',hintId:'hint',
          validationState:locked?'error':'none',required:locked,size:locked?'large':'small'}}>
          <Input defaultValue="Draft"/>
        </FieldContextProvider>
      </div>
      <span id="hint">Use a short title</span>
      <div id="choices" style={{display:'flex'}}>
        <RadioGroupProvider value={{name:'format',value:locked?'pdf':'html',required:true,
          layout:locked?'horizontal-stacked':'horizontal',disabled:locked}}>
          <Radio value="html" label="HTML"/>
          <Radio value="pdf" label="PDF"/>
        </RadioGroupProvider>
      </div>
      <Button>After</Button>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
