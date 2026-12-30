import React from 'react'
import { createRoot } from 'react-dom/client'
import { FluentProvider, AriaLiveAnnouncer, AnnounceProvider, useAnnounce,
  Button, webLightTheme, webDarkTheme } from '@fluentui/react-components'

const first = ['Inbox','Expired','Retry','Done','   ','Urgent','Both']
const last = ['Export','Share','Done']
function Sender({label,messages}) {
  const {announce} = useAnnounce()
  return <Button onClick={() => {
    for (const value of messages) {
      const options = {}
      if (['Retry','Both'].includes(value)) options.alert = true
      if (['Urgent','Both'].includes(value)) options.polite = true
      if (['Expired','Done'].includes(value)) options.batchId = 'save'
      if (value === 'Urgent') options.priority = 3
      if (value === 'Done') options.priority = 2
      if (['Export','Share'].includes(value)) options.priority = 1
      announce(value, options)
    }
  }}>{label}</Button>
}

function Announce() {
  const [active, setActive] = React.useState(true)
  const [log, setLog] = React.useState('')
  return <FluentProvider theme={window.dark ? webDarkTheme : webLightTheme}
    style={{display:'flex',flexDirection:'column'}}>
    {active && <AriaLiveAnnouncer>
      <Sender label="First" messages={first}/>
      <AnnounceProvider value={{announce:message=>setLog(message)}}>
        <Sender label="Nested" messages={['Private']}/>
      </AnnounceProvider>
      <Sender label="Last" messages={last}/>
    </AriaLiveAnnouncer>}
    <Button onClick={()=>setActive(value=>!value)}>Toggle scope</Button>
    <span id="custom">{log}</span>
  </FluentProvider>
}

createRoot(document.getElementById('app')).render(<Announce/>)
