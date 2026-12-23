// Shorten every topic proportionally. Never discard the end of the video.
({level, budget}) => {
  document.body.classList.add('compact')
  const sections=[...document.querySelectorAll('section')]
  if(level===1){
    const info=document.createElement("blockquote")
    info.textContent="Condensed for the 200-page limit. Download Markdown for the full notes."
    document.querySelector("h1").after(info)
    return
  }
  const review=document.querySelector('h2:last-of-type')
  if(level===2){
    document.querySelectorAll('section ul').forEach(list=>{
      while(list.children.length>1) list.lastElementChild.remove()
    })
    document.querySelectorAll('li ul').forEach(list=>list.remove())
    return
  }
  if(level===3){
    document.querySelectorAll('section ul, section p:has(+ul)').forEach(el=>el.remove())
    document.querySelectorAll('section+figure').forEach(el=>el.remove())
    for(const section of sections){
      const ps=[...section.querySelectorAll('p')]
      const explanation=ps.find(p=>p.textContent.startsWith('How it works'))
      for(const p of ps) if(p!==explanation && !p.closest('blockquote')) p.remove()
    }
    return
  }
  for(const section of sections){
    const p=section.querySelector(':scope > p')
    if(!p) continue
    const text=p.textContent
    if(text.length>budget){
      const prefix=text.slice(0,budget)
      const sentence=prefix.lastIndexOf('. ')
      p.textContent=prefix.slice(0,sentence>budget/2?sentence+1:prefix.lastIndexOf(' '))+'…'
    }
  }
  if(review){
    const questions=review.parentNode.querySelector('body > ul:last-child')
    if(questions && questions.children.length>30){
      const items=[...questions.children]
      items.forEach((item,i)=>{if(i%Math.ceil(items.length/30) && i!==items.length-1)item.remove()})
    }
  }
}
