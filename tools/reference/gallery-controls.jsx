import React from 'react'
import {createRoot} from 'react-dom/client'
import {Gallery,Section,ThemePreview} from './gallery-layout.jsx'
import {FluentProvider,webDarkTheme,webLightTheme,DrawerFooter,DrawerHeader,DrawerHeaderTitle,DrawerBody,OverlayDrawer,InlineDrawer,tokens,Button,Input,Textarea,Select,SearchBox,
  Card,CardHeader,CardFooter,CardPreview,Field,Avatar,PresenceBadge,Body1Strong,Body1,InfoButton,
  Dropdown,Combobox,Option,Listbox,OptionGroup,TagPicker,TagPickerControl,
  TagPickerGroup,TagPickerInput,TagPickerList,TagPickerOptionGroup,TagPickerOption,Tag} from '@fluentui/react-components'

function Cell({id,children,width}) {
  return <div id={id} data-cell="" style={{display:'flex',flexDirection:'column',width}}>{children}</div>
}
function Sheet() {
  const [selected,setSelected]=React.useState([])
  const [search,setSearch]=React.useState('')
  const [notes,setNotes]=React.useState('')
  const [color,setColor]=React.useState('')
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <Gallery>
      <Section>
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
        <Cell id="picker" width={360}><TagPicker selectedOptions={selected} onOptionSelect={(_,d)=>setSelected(d.selectedOptions)}>
          <TagPickerControl><TagPickerGroup aria-label="Selected reviewers">
            {selected.map(name=><Tag key={name} value={name} dismissible>{name}</Tag>)}
          </TagPickerGroup><TagPickerInput aria-label="Reviewers" placeholder="Add a reviewer"/></TagPickerControl>
          <TagPickerList><TagPickerOptionGroup label="Design team">
            {['Ada','Ben','Drew'].filter(n=>!selected.includes(n)).map(n=><TagPickerOption key={n} value={n}>{n}</TagPickerOption>)}
          </TagPickerOptionGroup></TagPickerList>
        </TagPicker></Cell>
        <Field data-row="" label="Summary" orientation="horizontal" hint="Optional">
          <Textarea root={{id:'summary','data-cell':''}} aria-label="Summary" placeholder="Describe the project"/>
        </Field>
        <Cell id="note" width={185}><Input aria-label="Review note" placeholder="Add an action for the team"/></Cell>
        <Cell id="filled" width={185}><Input aria-label="Review note" placeholder="Add an action for the team" defaultValue="Check contrast"/></Cell>
        {['','Work'].map(value=><Cell key={value} id={value?'work':'category'} width={250}>
          <Dropdown aria-label="Category" placeholder="Choose a category" defaultValue={value||undefined} defaultSelectedOptions={value?[value]:[]}>
            <Option>Personal</Option><Option>Work</Option>
          </Dropdown></Cell>)}
        <Cell id="color" width={250}><Combobox aria-label="Label color" placeholder="Choose a color" value={color} onOptionSelect={(_,d)=>setColor(d.optionText)}>
          <Option>Amber</Option><Option>Blue</Option><Option>Denim</Option>
        </Combobox></Cell>
      </Section>
    </Gallery>
  </FluentProvider>
}
// Preserve each measured row's preceding siblings and let the browser place the
// buttons. The sheet packs rows together, so only the row origin is independent.
function Row({gap=12,children}) {
  return <div data-row="" style={{display:'flex',alignItems:'center',gap}}>{children}</div>
}
function Action({id,children,...props}) {
  return <Button data-cell="" id={id} {...props}>{children}</Button>
}
function Portrait({photo=false}) {
  return <Row>
    <span style={{width:64,height:32}}/>
    <Avatar name="Ada Lovelace" size={32} color="colorful"/>
    <Avatar name="Sam Rivera" shape="square" color="brand"/>
    <Action id={photo?'initial':'show'}>{photo?'Show initials':'Show photo'}</Action>
    <PresenceBadge status="available"/>
    <span style={{width:20,height:20}}/>
    <Action id={photo?'otherStatus':'status'}>Change status</Action>
  </Row>
}
function Actions() {
  const [open,setOpen]=React.useState(false)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <Gallery>
      <Section>
        <Portrait/>
        <Portrait photo/>
        <Row>
          <Button appearance="primary" icon={<svg width="1em" height="1em" viewBox="0 0 20 20"/>}>Primary</Button>
          <Action id="secondary">Secondary</Action>
          <Action id="outline" appearance="outline">Outline</Action>
        </Row>
        <Row>
          <Action id="subtle" appearance="subtle">Subtle</Action>
          <Action id="transparent" appearance="transparent">Transparent</Action>
          <Action id="disabled" disabled>Disabled</Action>
        </Row>
        <Row>
          <Action id="saveName" appearance="primary">Save</Action>
          <Action id="resetName">Reset</Action>
        </Row>
        <Action id="resetColor">Reset color</Action>
        <Action id="clear">Clear notes</Action>
        <Action id="clearFields">Clear fields</Action>
      </Section>
      <div style={{background:tokens.colorNeutralBackground1,padding:'20px 24px'}}>
        <Row>
          <Body1Strong>Shared sizes · Large</Body1Strong>
          <InfoButton aria-label="About shared sizes" info="Quarter stays medium and the square stays 32 pixels wide."/>
          <Action id="resize">Change size</Action>
        </Row>
      </div>
      <Row>
        <Button>Report tools</Button><Button>Review changes</Button>
        <Action id="details">Report details</Action>
      </Row>
      <div style={{display:'flex'}}>
        <div style={{flex:1}}/>
        <InlineDrawer open position="end">
          <DrawerFooter data-row="">
            <Action id="export" appearance="primary">Export copy</Action>
            <Action id="done">Done</Action>
          </DrawerFooter>
        </InlineDrawer>
      </div>
      <Row gap={8}>
        <Button>Back to reviewers</Button>
        <Action id="review">Review notes</Action>
      </Row>
      <ThemePreview data-cell="" id="theme"/>
      <Card aria-label="Launch brief">
        <CardPreview><div style={{height:112,background:'#005a9e'}}/></CardPreview>
        <CardHeader data-row="" header={<Body1Strong>Quarterly report</Body1Strong>} description={<Body1>Finance team</Body1>}
          action={<Action id="view">View report</Action>}/>
        <CardFooter data-row="" action={<Action id="share">Share report</Action>}>
          <Button appearance="primary">Save report</Button>
        </CardFooter>
      </Card>
      <Button id="launch" onClick={()=>setOpen(true)}>Review report</Button>
    </Gallery>
    <OverlayDrawer position="end" open={open}>
      <DrawerHeader><DrawerHeaderTitle action={<Button appearance="subtle">Close preview</Button>}>
        Report preview
      </DrawerHeaderTitle></DrawerHeader>
      <DrawerBody>Report</DrawerBody>
      <DrawerFooter data-row=""><Action appearance="primary" id="finish">Finish review</Action></DrawerFooter>
    </OverlayDrawer>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(window.actions?<Actions/>:<Sheet/>)
