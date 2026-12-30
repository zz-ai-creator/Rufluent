import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Toolbar,ToolbarToggleButton,ToolbarRadioGroup,ToolbarRadioButton} from '@fluentui/react-components'

function Format(){
  const [history,add]=React.useReducer((s,key)=>s+key,'')
  const record=(_,d)=>add(d.name+':'+d.checkedItems.join(',')+';')
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{display:'flex',flexDirection:'column',padding:16,gap:12,height:360,boxSizing:'border-box'}}>
      <Toolbar aria-label="Text" defaultCheckedValues={{f:['B'],a:['L']}} onCheckedValueChange={record}>
        <ToolbarToggleButton name="f" value="B">Bold</ToolbarToggleButton>
        <ToolbarToggleButton name="f" value="I">Italic</ToolbarToggleButton>
        <ToolbarRadioGroup aria-label="Alignment">
          <ToolbarRadioButton name="a" value="L">Left</ToolbarRadioButton>
          <ToolbarRadioButton name="a" value="R">Right</ToolbarRadioButton>
        </ToolbarRadioGroup>
      </Toolbar>
      <Toolbar aria-label="Locked" checkedValues={{x:[]}} onCheckedValueChange={record}>
        <ToolbarToggleButton name="x" value="D">Draft</ToolbarToggleButton>
        <ToolbarToggleButton name="x" value="A" disabled>Archive</ToolbarToggleButton>
      </Toolbar>
      <div id="log">History {history}.</div>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Format/>)
