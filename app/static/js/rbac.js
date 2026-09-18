/**
 * Helpers JS para la selección masiva de permisos en formularios de Roles
 */
function toggleCategoryPermissions(categoryName, selectAll) {
  const checkboxes = document.querySelectorAll(`input[data-category="${categoryName}"]`);
  checkboxes.forEach(cb => {
    cb.checked = selectAll;
  });
}
