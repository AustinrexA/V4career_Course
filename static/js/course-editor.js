document.addEventListener("DOMContentLoaded",()=>{
 const sectionList=document.getElementById("section-list");
 const outcomeList=document.getElementById("outcome-list");
 const lessonTemplate=()=>`<div class="lesson-editor"><div class="lesson-grid">
 <label>Lesson title<input name="lesson_title[]" required placeholder="e.g. Introduction and setup"></label>
 <label>Lesson type<select name="lesson_type[]"><option value="video">Video</option><option value="text">Text</option><option value="resource">Resource</option></select></label>
 <label>Duration (minutes)<input type="number" name="lesson_duration[]" min="0" value="0"></label>
 <label>Section<select name="lesson_section[]" class="lesson-section-select"></select></label>
 <label class="span-2">Video / resource URL (optional)<input name="lesson_video_url[]" placeholder="Paste a video URL, or upload a video below"><input type="hidden" name="lesson_existing_video[]" value=""></label>
 <label class="span-2 lesson-upload-field">Upload lesson video<input type="file" name="lesson_video_file[]" accept=".mp4,.webm,.mov,.m4v,video/mp4,video/webm,video/quicktime"><small>MP4, WEBM, MOV or M4V. One video per lesson.</small><span class="selected-file-name"></span></label>
 <label class="span-2">Lesson text / description<textarea name="lesson_content[]" rows="2"></textarea></label>
 <label class="check-label"><input type="checkbox" class="preview-checkbox" value="yes"> Free preview lesson</label>
 </div><button type="button" class="remove-lesson">Remove lesson</button></div>`;
 const sectionTemplate=()=>`<div class="section-editor"><div class="section-editor-head"><label>Section title<input name="section_title[]" required placeholder="e.g. Getting started"></label><button type="button" class="remove-section">Remove section</button></div><div class="lesson-list"></div><button type="button" class="add-lesson">+ Add lesson</button></div>`;
 function syncIndexes(){
   const sections=[...sectionList.querySelectorAll(".section-editor")];
   let lessonIndex=0;
   sections.forEach((section,si)=>{
     section.querySelectorAll(".lesson-editor").forEach(lesson=>{
       const select=lesson.querySelector(".lesson-section-select");
       if(select){select.innerHTML="";sections.forEach((s,i)=>{const opt=document.createElement("option");opt.value=i;opt.textContent=s.querySelector('input[name="section_title[]"]').value||`Section ${i+1}`;if(i===si)opt.selected=true;select.append(opt);});}
       const checkbox=lesson.querySelector(".preview-checkbox");
       if(checkbox){checkbox.name=`preview_${lessonIndex}`;}
       lessonIndex++;
     });
   });
 }
 document.getElementById("add-section")?.addEventListener("click",()=>{sectionList.insertAdjacentHTML("beforeend",sectionTemplate());syncIndexes();});
 sectionList?.addEventListener("change",e=>{
   if(e.target.matches('input[type="file"][name="lesson_video_file[]"]')){
     const label=e.target.closest(".lesson-upload-field");
     const display=label?.querySelector(".selected-file-name");
     if(display) display.textContent=e.target.files?.[0] ? `Selected: ${e.target.files[0].name}` : "";
   }
 });
 sectionList?.addEventListener("click",e=>{
   if(e.target.closest(".add-lesson")){e.target.closest(".section-editor").querySelector(".lesson-list").insertAdjacentHTML("beforeend",lessonTemplate());syncIndexes();}
   if(e.target.closest(".remove-section")){e.target.closest(".section-editor").remove();syncIndexes();}
   if(e.target.closest(".remove-lesson")){e.target.closest(".lesson-editor").remove();syncIndexes();}
 });
 document.querySelector('[data-add="outcome"]')?.addEventListener("click",()=>outcomeList.insertAdjacentHTML("beforeend",'<div class="dynamic-row"><input name="outcomes[]" placeholder="Students will be able to..."><button type="button" class="remove-row">×</button></div>'));
 outcomeList?.addEventListener("click",e=>{if(e.target.closest(".remove-row"))e.target.closest(".dynamic-row").remove();});
 syncIndexes();
});