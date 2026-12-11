/* Grade Management System – small helpers that CSS cannot do alone.
   Kept in this file because the Content-Security-Policy only allows
   scripts from the same site (no inline JavaScript). */
(function () {
  "use strict";

  function prefersReducedMotion() {
    return window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  }

  function dismissFlash(flash) {
    if (!flash || !flash.parentNode) return;
    if (prefersReducedMotion()) {
      flash.remove();
      return;
    }
    flash.classList.add("is-hiding");
    var done = false;
    function remove() {
      if (done) return;
      done = true;
      if (flash.parentNode) flash.remove();
    }
    flash.addEventListener("animationend", remove);
    window.setTimeout(remove, 300);
  }

  document.addEventListener("click", function (event) {
    var button = event.target.closest(".flash-close");
    if (!button) return;
    dismissFlash(button.closest(".flash"));
  });

  /* "New grade" form: only show the students enrolled in the course
     of the chosen evaluation. Each evaluation option has data-course="3",
     each student option has data-courses="1 3" (his course ids). */
  function selectedCourse(evaluationSelect) {
    var option = evaluationSelect.options[evaluationSelect.selectedIndex];
    return option ? (option.getAttribute("data-course") || "") : "";
  }

  function studentIsInCourse(option, course) {
    var courses = (option.getAttribute("data-courses") || "").split(" ");
    return courses.indexOf(course) !== -1;
  }

  function filterStudents(evaluationSelect, studentSelect) {
    var course = selectedCourse(evaluationSelect);
    for (var i = 0; i < studentSelect.options.length; i++) {
      var option = studentSelect.options[i];
      if (option.value === "") continue;            // keep "— choose a student —"
      var show = course === "" || studentIsInCourse(option, course);
      option.hidden = !show;
      option.disabled = !show;
      if (!show && option.selected) studentSelect.value = "";
    }
  }

  function setUpGradeForm() {
    var evaluationSelect = document.getElementById("id_evaluation");
    var studentSelect = document.getElementById("id_etudiant");
    if (!evaluationSelect || !studentSelect) return;
    filterStudents(evaluationSelect, studentSelect);
    evaluationSelect.addEventListener("change", function () {
      filterStudents(evaluationSelect, studentSelect);
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", setUpGradeForm);
  } else {
    setUpGradeForm();
  }
})();
