import React from 'react'
import {createRoot} from 'react-dom/client'
import {PositioningConfigurationProvider,FluentProvider,Button,Popover,PopoverTrigger,PopoverSurface,webLightTheme,webDarkTheme} from '@fluentui/react-components'

function App() {
  const [history,set]=React.useState('')
  const record=x=>set(s=>s+x)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{height:400,background:window.dark?'#1f1f1f':'#fafafa',padding:'180px 64px 0',boxSizing:'border-box'}}>
    <div style={{display:'flex',gap:24}}>
      {['Details','Status','Options'].map((name,i)=>
        <PositioningConfigurationProvider key={name} value={({options})=>i===1?{...options,position:'below',align:'start'}:options}>
        <Popover withArrow={window.withArrow} size={['medium','small','large'][i]} appearance={[undefined,'inverted','brand'][i]}
          positioning='above'>
          <PopoverTrigger disableButtonEnhancement><Button>{name}</Button></PopoverTrigger>
          <PopoverSurface aria-label={name+' panel'}>
            <div style={{display:'flex',gap:8,flexDirection:'column'}}>
              {i===0&&<Button disabled>Skip</Button>}
              <Button onClick={()=>record('R')}>Review</Button>
              <Button onClick={()=>record('K')}>Keep</Button>
            </div>
          </PopoverSurface>
        </Popover></PositioningConfigurationProvider>)}
      <Button onClick={()=>record('A')}>After</Button>
    </div>
    <span id="history">History {history}.</span>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<App/>)
