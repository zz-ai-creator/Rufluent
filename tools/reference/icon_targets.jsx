import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button, FluentProvider, webDarkTheme, webLightTheme} from '@fluentui/react-components'

const glyph = <svg width="100%" height="100%" viewBox="0 0 20 20" aria-hidden="true">
  <path d="M4 4H16V16H4Z" fill="currentColor"/>
</svg>
const row = {display:'flex', alignItems:'center'}

function IconLabel({label, size}) {
  return <div className="group" style={{...row, gap:8}}>
    <span className="icon" aria-hidden="true"
      style={{display:'inline-flex', width:'1em', height:'1em', fontSize:size}}>{glyph}</span>
    <span className="label">{label}</span>
  </div>
}

function Page() {
  const [hits, setHits] = React.useState(0)
  const hit = () => setHits(count => count + 1)
  return <FluentProvider theme={window.dark ? webDarkTheme : webLightTheme}
    style={{width:'100vw', height:'100vh', boxSizing:'border-box', padding:24,
      display:'flex', flexDirection:'column', gap:24, fontSize:14, lineHeight:'20px'}}>
    <div style={{...row, gap:16}}>
      <Button aria-label="Small" size="small" icon={glyph} onClick={hit}/>
      <Button aria-label="Medium" size="medium" icon={glyph} onClick={hit}/>
      <Button aria-label="Large" size="large" icon={glyph} onClick={hit}/>
      <Button aria-label="Wide" size="medium" icon={glyph} onClick={hit}
        style={{width:45, maxWidth:45, height:45}}/>
      <Button onClick={hit}>Text</Button>
    </div>
    <div style={{...row, gap:24}}>
      <IconLabel label="Default icon"/>
      <IconLabel label="Sized icon" size={21}/>
    </div>
    <span id="hits">Hits {hits}</span>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
