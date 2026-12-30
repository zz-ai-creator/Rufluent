import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Toolbar,ToolbarButton,ToolbarGroup,ToolbarDivider} from '@fluentui/react-components'

function Commands(){
  const [history,add]=React.useReducer((s,key)=>s+key,'')
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{display:'flex',flexDirection:'column',padding:16,gap:12,height:360,boxSizing:'border-box'}}>
      <Toolbar aria-label="Edit">
        <ToolbarGroup>
          <ToolbarButton onClick={()=>add('C')}>Copy</ToolbarButton>
          <ToolbarButton disabled>Cut</ToolbarButton>
        </ToolbarGroup>
        <ToolbarDivider/>
        <ToolbarButton onClick={()=>add('P')}>Paste</ToolbarButton>
        <ToolbarButton onClick={()=>add('U')}>Undo</ToolbarButton>
      </Toolbar>
      <Toolbar aria-label="View" size="small">
        <ToolbarButton>Zoom</ToolbarButton><ToolbarButton>Reset</ToolbarButton>
      </Toolbar>
      <Toolbar aria-label="Share" size="large">
        <ToolbarButton>Send</ToolbarButton><ToolbarButton>Export</ToolbarButton>
      </Toolbar>
      <Toolbar aria-label="Arrange" vertical>
        <ToolbarGroup><ToolbarButton>Raise</ToolbarButton><ToolbarButton>Lower</ToolbarButton></ToolbarGroup>
        <ToolbarDivider/><ToolbarButton onClick={()=>add('M')}>Move</ToolbarButton>
      </Toolbar>
      <div id="log">History {history}.</div>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Commands/>)
