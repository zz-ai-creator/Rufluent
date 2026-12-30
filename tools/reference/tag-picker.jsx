import React from 'react'
import {createRoot} from 'react-dom/client'
import {TagPicker,TagPickerControl,TagPickerButton,TagPickerInput,TagPickerGroup,TagPickerList,TagPickerOption,TagPickerOptionGroup,Tag,Button,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'

function Page(){
  const [log,append]=React.useReducer((s,x)=>s+x,'')
  const [selected,setSelected]=React.useState(window.initial ?? [])
  const people=['Ada','Ben','Cleo','Drew']
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{padding:24,display:'flex',flexDirection:'column',alignItems:'flex-start',gap:16}}>
      <Button>Before</Button>
      <div style={{width:350}}>
        <TagPicker selectedOptions={selected}
          onOpenChange={(_,d)=>append(d.open?'+':'-')}
          onOptionSelect={(_,d)=>{append('['+d.selectedOptions.map(x=>x[0]).join('')+']');if(!window.locked)setSelected(d.selectedOptions)}}>
          <TagPickerControl>
            <TagPickerGroup aria-label="Chosen">
              {selected.map(name=><Tag key={name} value={name} dismissible>{name}</Tag>)}
            </TagPickerGroup>
            {window.useButton?<TagPickerButton aria-label="People" placeholder="Add people"/>:<TagPickerInput aria-label="People" placeholder="Add people"/>}
          </TagPickerControl>
          <TagPickerList>
            <TagPickerOptionGroup label="Team">
              {people.filter(name=>!selected.includes(name)).map(name=>
                <TagPickerOption key={name} value={name} disabled={name==='Cleo'}>{name}</TagPickerOption>)}
            </TagPickerOptionGroup>
          </TagPickerList>
        </TagPicker>
      </div>
      <Button>After</Button>
      <span id="log">History {log}.</span>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
