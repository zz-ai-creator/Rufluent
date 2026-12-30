import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider, webLightTheme, webDarkTheme, Button, Label, Input,
  FieldContextProvider, RadioGroupProvider, Radio} from '@fluentui/react-components'

function Review() {
  const [open, setOpen] = React.useState(true)
  const [policy, setPolicy] = React.useState('optional')
  const [name, setName] = React.useState('')
  const required = policy === 'required'
  const missing = required && !name.trim()
  const row = {display:'flex', alignItems:'center'}
  const hint = missing ? 'contact-error' : 'contact-hint'
  const description = {fontSize:12, lineHeight:'16px', color:missing
    ? 'var(--colorPaletteRedForeground1)' : 'var(--colorNeutralForeground3)'}
  return <FluentProvider theme={window.dark ? webDarkTheme : webLightTheme}>
    <main style={{background:window.dark?'var(--colorNeutralBackground2)':'var(--colorNeutralBackground3)', padding:12, display:'flex', flexDirection:'column', gap:16}}>
      <div style={{position:'absolute',top:12,left:20,display:'flex',gap:8}}>
        <Button onClick={()=>setOpen(false)}>Cards</Button>
        <Button onClick={()=>setOpen(true)}>Fields</Button>
      </div>
      <Button onClick={() => {setName(''); setPolicy('optional')}}>Clear fields</Button>
      {open && <section style={{display:'flex', flexDirection:'column', gap:6, padding:'14px 24px',
        border:'1px solid var(--colorNeutralStroke2)', borderRadius:8, background:'var(--colorNeutralBackground1)'}}>
        <div style={{...row, justifyContent:'space-between'}}>
          <Label id="contact-label" htmlFor="review-contact" required={required}>Review contact</Label>
          <div role="radiogroup" aria-label="Contact policy" style={row} onChange={e=>setPolicy(e.target.value)}>
            <RadioGroupProvider value={{name:'contact-policy',value:policy,layout:'horizontal'}}>
              <Radio value="optional" label="Optional"/>
              <Radio value="required" label="Required"/>
            </RadioGroupProvider>
          </div>
        </div>
        <FieldContextProvider value={{generatedControlId:'review-contact',labelId:'contact-label',hintId:hint,
          validationState:missing?'error':'none',required}}>
          <Input value={name} placeholder="Name or email" onChange={e=>setName(e.target.value)}/>
        </FieldContextProvider>
        {missing ? <div role="alert" id={hint} style={description}>Enter a review contact</div>
          : <span id={hint} style={description}>Who can answer questions about this project?</span>}
      </section>}
    </main>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Review/>)
