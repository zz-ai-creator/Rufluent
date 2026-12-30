import React from 'react'
import {createRoot} from 'react-dom/client'
import {Rating,Button,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'

function Page(){
  const [history,setHistory]=React.useState('')
  const [score,setScore]=React.useState(1.5)
  function record(_,data){setHistory(h=>h+data.value+' ')}
  function propose(event,data){
    record(event,data)
    if(data.value!==2) setScore(data.value)
  }
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{padding:24,display:'flex',flexDirection:'column',alignItems:'flex-start',gap:24}}>
      <Button>Before</Button>
      <Rating aria-label="Quality" name="quality" defaultValue={3} onChange={record}/>
      <Rating aria-label="Service" name="service" color="brand" step={0.5} value={score} onChange={propose}/>
      <Button>After</Button>
      <span id="log">History {history}.</span>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
