import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webDarkTheme,webLightTheme,DrawerFooter,DrawerHeader,DrawerHeaderTitle,DrawerBody,OverlayDrawer,teamsLightTheme,tokens,Button,Input,Textarea,Select,SearchBox,
  Dropdown,Combobox,Option,Listbox,OptionGroup,TagPicker,TagPickerControl,
  TagPickerGroup,TagPickerInput,TagPickerList,TagPickerOptionGroup,TagPickerOption,Tag} from '@fluentui/react-components'

function Cell({id,children,width=546}) {
  return <div id={id} data-cell="" style={{display:'flex',flexDirection:'column',width}}>{children}</div>
}
function Sheet() {
  const [selected,setSelected]=React.useState([])
  const [search,setSearch]=React.useState('')
  const [notes,setNotes]=React.useState('')
  const [color,setColor]=React.useState('')
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{display:'flex',padding:16,gap:24}}>
      <div style={{display:'flex',flexDirection:'column',gap:16}}>
        <Cell id="list"><Listbox aria-label="Destination">
          <OptionGroup label="Destination"><Option>Research</Option><Option>Operations</Option></OptionGroup>
        </Listbox></Cell>
        <Cell id="empty"><Input aria-label="Name" placeholder="Enter a name"/></Cell>
        <Cell id="saved"><Input aria-label="Name" defaultValue="AB" placeholder="Enter a name"/></Cell>
        <Cell id="search"><SearchBox aria-label="Find saved name" placeholder="Find saved name" value={search} onChange={(_,d)=>setSearch(d.value)}/></Cell>
        <Cell id="notes"><Textarea aria-label="Notes" placeholder="Add a summary" value={notes} onChange={(_,d)=>setNotes(d.value)}/></Cell>
        <Cell id="preview"><Textarea aria-label="Preview" appearance="filled-darker" readOnly value={notes}/></Cell>
        <Cell id="project"><Input aria-label="Project" required aria-invalid="true" placeholder="Project name"/></Cell>
        <Cell id="contact"><Input aria-label="Review contact" placeholder="Name or email"/></Cell>
        <Cell id="encoding"><Select aria-label="Encoding">
          <option value="">Use default encoding</option><option disabled value="legacy">Legacy</option>
          <option value="utf8">UTF-8</option><option value="utf16">UTF-16</option>
        </Select></Cell>
      </div>
      <div style={{display:'flex',flexDirection:'column',gap:16}}>
        <Cell id="picker" width={360}><TagPicker selectedOptions={selected} onOptionSelect={(_,d)=>setSelected(d.selectedOptions)}>
          <TagPickerControl><TagPickerGroup aria-label="Selected reviewers">
            {selected.map(name=><Tag key={name} value={name} dismissible>{name}</Tag>)}
          </TagPickerGroup><TagPickerInput aria-label="Reviewers" placeholder="Add a reviewer"/></TagPickerControl>
          <TagPickerList><TagPickerOptionGroup label="Design team">
            {['Ada','Ben','Drew'].filter(n=>!selected.includes(n)).map(n=><TagPickerOption key={n} value={n}>{n}</TagPickerOption>)}
          </TagPickerOptionGroup></TagPickerList>
        </TagPicker></Cell>
        <Cell id="summary" width={365.82}><Textarea aria-label="Summary" placeholder="Describe the project"/></Cell>
        <Cell id="note" width={185}><Input aria-label="Review note" placeholder="Add an action for the team"/></Cell>
        <Cell id="filled" width={185}><Input aria-label="Review note" placeholder="Add an action for the team" defaultValue="Check contrast"/></Cell>
        {['','Work'].map(value=><Cell key={value} id={value?'work':'category'} width={250}>
          <Dropdown aria-label="Category" placeholder="Choose a category" defaultValue={value||undefined} defaultSelectedOptions={value?[value]:[]}>
            <Option>Personal</Option><Option>Work</Option>
          </Dropdown></Cell>)}
        <Cell id="color" width={250}><Combobox aria-label="Label color" placeholder="Choose a color" value={color} onOptionSelect={(_,d)=>setColor(d.optionText)}>
          <Option>Amber</Option><Option>Blue</Option><Option>Denim</Option>
        </Combobox></Cell>
      </div>
    </div>
  </FluentProvider>
}
// Fractional origins reproduce the Gallery's device-pixel phase. Widths come from Button.
function Actions() {
  const [open,setOpen]=React.useState(false)
  const actions=[
    ['show','Show photo'],['initial','Show initials'],['status','Change status',.859375],
    ['otherStatus','Change status',.78125],['resize','Change size',.6875],
    ['secondary','Secondary',.59375],['outline','Outline',.59375,'outline'],
    ['subtle','Subtle',0,'subtle'],['transparent','Transparent',0,'transparent'],
    ['disabled','Disabled',.59375],['details','Report details',.015625],
    ['export','Export copy',0,'primary'],['done','Done',.046875],
    ['review','Review notes',.6875],
    ['theme','Switch theme',.203125,'primary'],['resetColor','Reset color'],
    ['saveName','Save',0,'primary'],['resetName','Reset'],['clear','Clear notes'],
    ['clearFields','Clear fields'],['share','Share report',.640625],['view','View report',.546875]
  ]
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{display:'grid',gridTemplateColumns:'repeat(4, 200px)',gap:20,padding:16}}>
      {actions.map(([id,text,phase=0,appearance])=>
        <div key={id} id={id} data-cell="" style={{display:'flex',marginLeft:phase,gridColumn:['clear','clearFields','resetColor'].includes(id)?'span 3':undefined,
          background:['details','review'].includes(id)?tokens.colorNeutralBackground2:undefined,
          boxShadow:['details','review'].includes(id)?'0 0 0 6px '+tokens.colorNeutralBackground2:undefined}}>
          {id==='theme'?<FluentProvider theme={teamsLightTheme} style={{padding:6,margin:-6}}>
            <Button appearance={appearance}>{text}</Button>
          </FluentProvider>:<Button disabled={id==='disabled'} appearance={appearance} style={['clear','clearFields','resetColor'].includes(id)?{width:546}:undefined}>{text}</Button>}
        </div>)}
    </div>
    <Button id="launch" onClick={()=>setOpen(true)}>Review report</Button>
    <OverlayDrawer position="end" open={open}>
      <DrawerHeader><DrawerHeaderTitle action={<Button appearance="subtle">Close preview</Button>}>
        Report preview
      </DrawerHeaderTitle></DrawerHeader>
      <DrawerBody>Report</DrawerBody>
      <DrawerFooter id="finish" data-cell=""><Button appearance="primary">Finish review</Button></DrawerFooter>
    </OverlayDrawer>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(window.actions?<Actions/>:<Sheet/>)
