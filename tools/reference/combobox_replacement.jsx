import React from 'react'
import {createRoot} from 'react-dom/client'
import {flushSync} from 'react-dom'
import {Combobox, Option, Button, FluentProvider, webLightTheme, webDarkTheme} from '@fluentui/react-components'

const fixedOptions = [
  <Option key="A" value="A">Amber</Option>,
  <Option key="B" value="B">Blue</Option>,
  <Option key="C" value="C" disabled>Coral</Option>,
  <Option key="D" value="D">Denim</Option>,
]

function Example() {
  const [mode, setMode] = React.useState('Local')
  const [value, setValue] = React.useState('')
  const [selected, setSelected] = React.useState([])
  const [history, append] = React.useReducer((text, s) => s === null ? '' : text + s, '')
  const [events, record] = React.useReducer((text, s) => s === null ? '' : text + s, '')
  const local = mode === 'Local'
  const reset = name => {
    setMode(name)
    setValue(name === 'Local' ? '' : 'Blue')
    setSelected(name === 'Local' ? [] : ['B'])
    append(null)
    record(null)
  }
  const input = e => {
    const text = e.target.value
    append('(' + text + ')')
    if (mode === 'Accept') setValue(text)
    if (mode === 'Rewrite') setValue('Denim')
  }
  const pick = (_, data) => {
    append('[' + data.selectedOptions.join('') + ']')
    if (mode === 'Accept') {
      setValue(({A:'Amber', B:'Blue', D:'Denim'})[data.selectedOptions[0]] || '')
      setSelected(data.selectedOptions)
    }
  }
  const ref = React.useRef(null)
  React.useLayoutEffect(() => {
    const root = ref.current
    const commit = event => record('C' + event.target.value + '|')
    root.addEventListener('change', commit)
    return () => root.removeEventListener('change', commit)
  }, [])
  return <FluentProvider theme={window.dark ? webDarkTheme : webLightTheme}>
    <div ref={ref} onInput={e => record('I' + e.target.value + '|')}
      style={{padding:20,display:'flex',flexDirection:'column',alignItems:'flex-start',gap:12}}>
      <div style={{display:'flex',gap:8}}>
        {['Local','Accept','Reject','Rewrite'].map(name =>
          <Button key={name} onClick={() => reset(name)}>{name}</Button>)}
      </div>
      <Combobox key={mode} aria-label="Colors" placeholder="Choose a color"
        {...(local ? {} : {value, selectedOptions:selected})}
        onInput={input} onOpenChange={(_, data) => append(data.open ? '+' : '-')} onOptionSelect={pick}>
        {window.stableChildren ? fixedOptions : fixedOptions.slice()}
      </Combobox>
      <Button>Done</Button>
      <span id="mode">Mode {mode}.</span>
      <span id="model">Model {value}|{selected.join('')}.</span>
      <span id="history">History {history}.</span>
      <span id="events">Events {events}.</span>
    </div>
  </FluentProvider>
}

const root = createRoot(document.getElementById('app'))
for (const type of ['input','change']) {
  document.addEventListener(type, e => window.nativeEvents.push([
    type, e.target.value, e.inputType ?? null, e.target.selectionStart, e.target.selectionEnd,
  ]))
}
window.reset = name => {
  window.nativeEvents = []
  flushSync(() => root.render(<Example key={name}/>))
}
