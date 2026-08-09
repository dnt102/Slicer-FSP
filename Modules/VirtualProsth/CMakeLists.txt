#-----------------------------------------------------------------------------
set(MODULE_NAME VirtualProsth)

#-----------------------------------------------------------------------------
set(MODULE_PYTHON_SCRIPTS
  ${MODULE_NAME}.py
  )

set(MODULE_PYTHON_RESOURCES
  Resources/Icons/${MODULE_NAME}.png  
  Resources/Icons/vpeng.png  
  Resources/Icons/vpgr.png  
  Resources/teeth/v11.stl
  Resources/teeth/v12.stl
  Resources/teeth/v13.stl
  Resources/teeth/v14.stl
  Resources/teeth/v15.stl
  Resources/teeth/v16.stl
  Resources/teeth/v17.stl
  Resources/teeth/v21.stl
  Resources/teeth/v22.stl
  Resources/teeth/v23.stl
  Resources/teeth/v24.stl
  Resources/teeth/v25.stl
  Resources/teeth/v26.stl
  Resources/teeth/v27.stl
  Resources/teeth/v31.stl
  Resources/teeth/v32.stl
  Resources/teeth/v33.stl
  Resources/teeth/v34.stl
  Resources/teeth/v35.stl
  Resources/teeth/v36.stl
  Resources/teeth/v37.stl
  Resources/teeth/v41.stl
  Resources/teeth/v42.stl
  Resources/teeth/v43.stl
  Resources/teeth/v44.stl
  Resources/teeth/v45.stl
  Resources/teeth/v46.stl
  Resources/teeth/v47.stl
  Resources/UI/${MODULE_NAME}.ui
  )

#-----------------------------------------------------------------------------
slicerMacroBuildScriptedModule(
  NAME ${MODULE_NAME}
  SCRIPTS ${MODULE_PYTHON_SCRIPTS}
  RESOURCES ${MODULE_PYTHON_RESOURCES}
  WITH_GENERIC_TESTS
  )

#-----------------------------------------------------------------------------
# Εγκατάσταση ολόκληρου του φακέλου teeth
install(
  DIRECTORY Resources/teeth
  DESTINATION ${Slicer_INSTALL_MODULES_DIR}/${MODULE_NAME}/Resources
)

#-----------------------------------------------------------------------------
if(BUILD_TESTING)

  # Register the unittest subclass in the main script as a ctest.
  # Note that the test will also be available at runtime.
  slicer_add_python_unittest(SCRIPT ${MODULE_NAME}.py)

  # Additional build-time testing
  add_subdirectory(Testing)
endif()
