import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,InfoLabel,InfoButton,Button} from '@fluentui/react-components'

window.changes=[]
function popup(key){
  return {onOpenChange:(_,data)=>window.changes.push(key+(data.open?'+':'-'))}
}
createRoot(document.getElementById('app')).render(
  <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{display:'flex',alignItems:'flex-start',flexDirection:'column',gap:20,padding:'88px 32px 0'}}>
      <InfoButton aria-label="About" info="About reports" popover={popup('A')}/>
      <InfoLabel size="small" info="Unique identifier" infoButton={{popover:popup('C')}}>Code</InfoLabel>
      <InfoLabel info="Shown on reports" infoButton={{popover:popup('N')}}>Name</InfoLabel>
      <InfoLabel size="large" info="Visible to your team" infoButton={{popover:popup('T')}}>Team</InfoLabel>
      <InfoLabel>Optional</InfoLabel>
      <Button>Continue</Button>
    </div>
  </FluentProvider>
)
