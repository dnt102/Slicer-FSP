import logging
import os
from typing import Annotated, Optional
import qt
import vtk
import ctk

import slicer
from slicer.i18n import tr as _
from slicer.i18n import translate
from slicer.ScriptedLoadableModule import *
from slicer.util import VTKObservationMixin
from slicer.parameterNodeWrapper import (
    parameterNodeWrapper,
    WithinRange,
)

from slicer import vtkMRMLScalarVolumeNode


#
# SurgicalGuide
#


class SurgicalGuide(ScriptedLoadableModule):
    """Uses ScriptedLoadableModule base class, available at:
    https://github.com/Slicer/Slicer/blob/main/Base/Python/slicer/ScriptedLoadableModule.py
    """

    def __init__(self, parent):
        ScriptedLoadableModule.__init__(self, parent)
        self.parent.title = _("Surgical Guide")  
        self.parent.categories = [translate("qSlicerAbstractCoreModule", "Examples")]
        self.parent.dependencies = []  
        self.parent.contributors = ["Dimitris Trikeriotis (Gnathion)"]  
        self.parent.helpText = _("""
To create the surgical guide.
See more information in <a href="https://github.com/organization/projectname#SurgicalGuide">module documentation</a>.
""")
        # TODO: replace with organization, grant and thanks
        self.parent.acknowledgementText = _("""
This file was originally developed by Jean-Christophe Fillion-Robin, Kitware Inc., Andras Lasso, PerkLab,
and Steve Pieper, Isomics, Inc. and was partially funded by NIH grant 3P41RR013218-12S1.
""")


#
# SurgicalGuideParameterNode
#


##@parameterNodeWrapper


@parameterNodeWrapper
class SurgicalGuideParameterNode:    

    curveSelector:slicer.vtkMRMLMarkupsClosedCurveNode=None
    baseSelector:slicer.vtkMRMLModelNode=None
    ringSelector:slicer.vtkMRMLModelNode=None

    offset_selector:Annotated[float, WithinRange(0.0, 100.0)] = 0.0
    thickness_selector:Annotated[float, WithinRange(0.0, 100.0)] = 3.0
    medianSmooth_selector:Annotated[float, WithinRange(0.0, 100.0)] = 0.4
    ClosingSmooth_selector:Annotated[float, WithinRange(0.0, 100.0)] = 0.4
    Gaussian_selector:Annotated[float, WithinRange(0.0, 100.0)] = 0.2
        
class SurgicalGuideGui:
    def __init__(self, ui):
        self.curveSelector=ui.curveSelector
        self.baseSelector=ui.baseSelector
        self.ringSelector=ui.ringSelector
        
        self.offset_selector=ui.offset_selector
        self.thickness_selector=ui.thickness_selector
        self.medianSmooth_selector=ui.medianSmooth_selector
        self.ClosingSmooth_selector=ui.ClosingSmooth_selector
        self.Gaussian_selector=ui.Gaussian_selector


#
# SurgicalGuideWidget
#


class SurgicalGuideWidget(ScriptedLoadableModuleWidget, VTKObservationMixin):
    """Uses ScriptedLoadableModuleWidget base class, available at:
    https://github.com/Slicer/Slicer/blob/main/Base/Python/slicer/ScriptedLoadableModule.py
    """

    def __init__(self, parent=None) -> None:
        """Called when the user opens the module the first time and the widget is initialized."""
        ScriptedLoadableModuleWidget.__init__(self, parent)
        VTKObservationMixin.__init__(self)  # needed for parameter node observation
        self.logic = None
        self._parameterNode = None
        self._parameterNodeGuiTag = None

    def setup(self) -> None:
        """Called when the user opens the module the first time and the widget is initialized."""
        ScriptedLoadableModuleWidget.setup(self)

        # Load widget from .ui file (created by Qt Designer).
        # Additional widgets can be instantiated manually and added to self.layout.
        uiWidget = slicer.util.loadUI(self.resourcePath("UI/SurgicalGuide.ui"))
        self.layout.addWidget(uiWidget)
        self.ui = slicer.util.childWidgetVariables(uiWidget)

        # Βρες το developer collapsible button
        self.ui.devCollapsible = self.layout.itemAt(0).widget()

        if isinstance(self.ui.devCollapsible, ctk.ctkCollapsibleButton):
            self.ui.devCollapsible.setProperty("collapsed", True) # το κλείνεις by default

        # Set scene in MRML widgets. Make sure that in Qt designer the top-level qMRMLWidget's
        # "mrmlSceneChanged(vtkMRMLScene*)" signal in is connected to each MRML widget's.
        # "setMRMLScene(vtkMRMLScene*)" slot.
        uiWidget.setMRMLScene(slicer.mrmlScene)

        # Create logic class. Logic implements all computations that should be possible to run
        # in batch mode, without a graphical user interface.
        self.logic = SurgicalGuideLogic()

        # Connections

        # These connections ensure that we update parameter node when scene is closed
        self.addObserver(slicer.mrmlScene, slicer.mrmlScene.StartCloseEvent, self.onSceneStartClose)
        self.addObserver(slicer.mrmlScene, slicer.mrmlScene.EndCloseEvent, self.onSceneEndClose)

        # Buttons


        self.ui.advancedCollapsibleButton.setProperty("collapsed", True)

        self.ui.grbutton.connect('clicked(bool)', self.OnGreek)
        self.ui.engbutton.connect('clicked(bool)', self.OnEnglish)

        self.ui.CreateButton.clicked.connect(self.onCreateGuide)
        self.ui.cleanupButton.clicked.connect(self.cleanupScene)

        self.ui.defaultbutton.clicked.connect(self.redefault)


        self.ui.curveSelector.nodeAdded.connect(self.onnewclosedcurvepoints)


        self.greek()
        self.english()
        self.reloadicon()       

       
        self.ModelCheckBoxFiltering()
       
        # Make sure parameter node is initialized (needed for module reload)
        self.initializeParameterNode()




    def greek(self):
        icon = qt.QIcon(os.path.join(self.resourcePath("Icons"), "gr.png"))        
        self.ui.grbutton.setIcon(icon)        


    def english(self):
        icon = qt.QIcon(os.path.join(self.resourcePath("Icons"), "eng.png"))        
        self.ui.engbutton.setIcon(icon)


    def reloadicon(self):
        icon = qt.QIcon(os.path.join(self.resourcePath("Icons"), "guide.png"))        
        self.ui.defaultbutton.setIcon(icon)        


    def OnGreek(self):

        self.ui.inputsCollapsibleButton.setText("Εισαγωγή παραμέτρων")
        self.ui.advancedCollapsibleButton.setText("Προχωρημένες ρυθμίσεις")
        self.ui.label.setText("Επιλογή κλειστής καμπύλης:")        
        self.ui.label_2.setText("Επιλογή βάσης:")        
        self.ui.label_3.setText("Επιλογή δακτυλίου:")
        self.ui.label_7.setText("Εύρος κελύφους:")
        self.ui.label_6.setText("Smooth_Median:")        
        self.ui.label_5.setText("Smoooth_Closing holes:")
        self.ui.label_4.setText("Gaussian SD:")
        self.ui.label_8.setText("Επιλογή Offset βάσης:")
        
        self.ui.CreateButton.setText("Δημιουργία Κελύφους / Οδηγού")
        self.ui.cleanupButton.setText("Καθαρισμός σκηνής")
        self.ui.defaultbutton.setText("Επαναφόρτωση")



    def OnEnglish(self):

        self.ui.inputsCollapsibleButton.setText("Inputs")
        self.ui.advancedCollapsibleButton.setText("Advanced")
        self.ui.label.setText("Select closed curve:")        
        self.ui.label_2.setText("Select base model:")        
        self.ui.label_3.setText("Select tube ring:")
        self.ui.label_7.setText("Select shell thickness:")
        self.ui.label_6.setText("Smooth_Median")        
        self.ui.label_5.setText("Smoooth_Closing holes:")
        self.ui.label_4.setText("Gaussian SD:")
        self.ui.CreateButton.setText("Create Shell / Guide")
        self.ui.cleanupButton.setText("Clean Scene (Reset)")
        self.ui.defaultbutton.setText("Reload")
        self.ui.label_8.setText("Select base offset:")




    def redefault(self):
        slicer.util.reloadScriptedModule("SurgicalGuide")



    def onnewclosedcurvepoints(self):
        
        slicer.app.layoutManager().setLayout(slicer.vtkMRMLLayoutNode.SlicerLayoutOneUp3DView)    
        placeModePersistence = 1
        slicer.modules.markups.logic().StartPlaceMode(placeModePersistence) 




    def ModelCheckBoxFiltering(self):
        
        for node in slicer.util.getNodesByClass("vtkMRMLModelNode"):
            if "guidering" in node.GetName().lower():
                node.SetAttribute("GuideType", "Ring")
                print(node)
                
                self.ui.ringSelector.addAttribute("vtkMRMLModelNode", "GuideType", "Ring")
                
        


    def CurveAndClip(self):
        curveNode = slicer.mrmlScene.GetFirstNodeByName(self.ui.curveSelector.currentNode().GetName())
        curveNode.ResampleCurveWorld(1)
        modelNode=slicer.mrmlScene.GetFirstNodeByName(self.ui.baseSelector.currentNode().GetName())
        curveNode.SetCurveTypeToShortestDistanceOnSurface()
        curveNode.SetAndObserveShortestDistanceSurfaceNode(modelNode)
        print(f"✅ '{curveNode.GetName()}' constrained to surface '{modelNode.GetName()}'")
        extractLargestPart = False        
           
        # Get VTK data objects from MRML nodes
        curvePoints = curveNode.GetCurvePointsWorld()
        meshToClip = modelNode.GetMesh()  # we should apply transform to World

        # Clip model with curve
        loop = vtk.vtkSelectPolyData()
        loop.SetLoop(curvePoints)
        loop.GenerateSelectionScalarsOn()
        loop.SetInputData(meshToClip)
        loop.SetSelectionModeToLargestRegion()
        clip = vtk.vtkClipPolyData()
        clip.InsideOutOn()
        clip.SetInputConnection(loop.GetOutputPort())
        clip.GenerateClippedOutputOn()
        clip.Update()
        clippedOutput = clip.GetOutput() if extractLargestPart else clip.GetClippedOutput()

        connectivity = vtk.vtkConnectivityFilter()
        connectivity.SetInputData(clippedOutput)
        connectivity.Update()
        clippedOutput2 = connectivity.GetOutput()

        # Remove unused points
        cleaner = vtk.vtkCleanPolyData()
        cleaner.SetInputData(clippedOutput2)
        cleaner.Update()
        cleanedClippedOutput = cleaner.GetOutput()


        
        numCells = cleanedClippedOutput.GetNumberOfCells()
        
        
        if numCells < 100:
            print(f"[ERROR] Clipping failed. Cells found: {numCells}")
            slicer.util.errorDisplay("Η καμπύλη δεν περικλείει επαρκή επιφάνεια στο μοντέλο.\n\n"
                                     "Βεβαιωθείτε ότι:\n"
                                     "1. Η καμπύλη είναι κλειστή.\n"
                                     "2. Όλα τα σημεία ακουμπούν πάνω στο μοντέλο.\n"
                                     "3. Η καμπύλη δεν διασταυρώνεται με τον εαυτό της.")
            return False 

       
        curveNode = slicer.mrmlScene.GetFirstNodeByName(self.ui.curveSelector.currentNode().GetName())
        if not curveNode.GetCurveClosed():
            slicer.util.delayDisplay("Προσοχή: Η καμπύλη δεν είναι κλειστή! Το Clipping μπορεί να αποτύχει.", 3000)
            
        
        # Save result to new node
        clippedModel = slicer.modules.models.logic().AddModel(cleanedClippedOutput)
        clippedModel.GetDisplayNode().SetActiveScalarName("")
        clippedModel.GetDisplayNode().BackfaceCullingOff()
        clippedModel.SetName('guideshellbase')
        clippedModel.GetDisplayNode().SetVisibility(False)
        
        print(clippedModel.GetNodeTagName())
        print(clippedModel.GetName())
        print(clippedModel.GetID())

        # Set up Hollow tool
        hollowModeler = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLDynamicModelerNode")
        hollowModeler.SetToolName("Hollow")
        hollowModeler.SetNodeReferenceID("Hollow.InputModel", clippedModel.GetID())
        hollowedModelNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode", 'guideshell')  # this node will store the hollow model

        hollowModeler.SetNodeReferenceID("Hollow.OutputModel", hollowedModelNode.GetID())
       
        # Για το Hollow (Attribute)
        thicknessValue = str(self.ui.thickness_selector.value) # Μετατροπή float -> string
        hollowModeler.SetAttribute("ShellThickness", thicknessValue)

        hollowModeler.SetContinuousUpdate(True)
        hollowedModelNode.GetDisplayNode().SetVisibility(False)

        modelNode.GetDisplayNode().SetVisibility(False)
        hollowedModelNode.CreateDefaultDisplayNodes()
        hollowedModelNode.GetDisplayNode().SetOpacity(1.0)

        return True   

    def VolumeAndEditor(self):

        
        originalVolume = slicer.mrmlScene.GetFirstNodeByClass("vtkMRMLScalarVolumeNode")
        modelNode=slicer.mrmlScene.GetFirstNodeByName(self.ui.baseSelector.currentNode().GetName())
       
        roiNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsROINode", "Crop_ROI")    
        displayNode = roiNode.GetDisplayNode()    
        if displayNode:
            displayNode.SetVisibility(False)
        bounds = [0.0] * 6
        modelNode.GetBounds(bounds)
        
        center = [(bounds[0]+bounds[1])/2, (bounds[2]+bounds[3])/2, (bounds[4]+bounds[5])/2]
        radius = [(bounds[1]-bounds[0])/2 + 5, (bounds[3]-bounds[2])/2 + 5, (bounds[5]-bounds[4])/2 + 5]
        roiNode.SetXYZ(center)
        roiNode.SetRadiusXYZ(radius)
        
        cropVolumeLogic = slicer.modules.cropvolume.logic()
        cropParameters = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLCropVolumeParametersNode")

        cropParameters.SetInputVolumeNodeID(originalVolume.GetID())
        cropParameters.SetROINodeID(roiNode.GetID())

        croppedVolume = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLScalarVolumeNode", "SubVolume_0.1mm")
        cropParameters.SetOutputVolumeNodeID(croppedVolume.GetID())
        print(croppedVolume)


        
        originalSpacing = originalVolume.GetSpacing()[0] # Υποθέτουμε (x=y=z)        
      
        targetSpacing = 0.1        
        
        scaleFactor = targetSpacing / originalSpacing
        
      
        cropParameters.SetSpacingScalingConst(scaleFactor)
        cropParameters.SetInterpolationMode(slicer.vtkMRMLCropVolumeParametersNode.InterpolationLinear)   


        cropVolumeLogic.Apply(cropParameters) 
        
        slicer.app.processEvents()

        imageData = croppedVolume.GetImageData()
        dims = imageData.GetDimensions()
        
        print("Dimensions:", dims)
        print("Spacing:", croppedVolume.GetSpacing())

        print("Final spacing:", croppedVolume.GetSpacing())
        print("Has image data:", croppedVolume.GetImageData() is not None)

        slicer.mrmlScene.RemoveNode(roiNode)
        slicer.mrmlScene.RemoveNode(cropParameters)

        print(f"Crop Complete! New Volume Spacing: {croppedVolume.GetSpacing()[0]:.2f} mm")

       
        finalVolume=slicer.util.getNode("SubVolume_0.1mm")
        modelNode2 = slicer.mrmlScene.GetFirstNodeByName("guideshell")

        segmentationNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLSegmentationNode", "Surgical_Guide_Design")
        segmentationNode.SetReferenceImageGeometryParameterFromVolumeNode(finalVolume)

        slicer.modules.segmentations.logic().ImportModelToSegmentationNode(modelNode, segmentationNode)
        slicer.modules.segmentations.logic().ImportModelToSegmentationNode(modelNode2, segmentationNode)

        editorWidget = slicer.modules.segmenteditor.widgetRepresentation().self().editor
        editorWidget.setMRMLScene(slicer.mrmlScene)

        
        segmentEditorNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLSegmentEditorNode")
        editorWidget.setMRMLSegmentEditorNode(segmentEditorNode)

        
        editorWidget.setSegmentationNode(segmentationNode)
        editorWidget.setSourceVolumeNode(finalVolume)

        print("Ο Segment Editor είναι έτοιμος στην ανάλυση 0.1mm!")
        segmentId = segmentationNode.GetSegmentation().GetSegmentIdBySegmentName("guideshell")
        editorWidget.setCurrentSegmentID(segmentId)

        editorWidget.setActiveEffectByName("Smoothing")
        effect = editorWidget.activeEffect()
        effect.setParameter("SmoothingMethod", "MEDIAN")
        #effect.setParameter("KernelSizeMm", "0.4")
        effect.setParameter("KernelSizeMm", str(self.ui.medianSmooth_selector.value))

        effect.self().onApply()
        slicer.app.processEvents()

        editorWidget.setActiveEffectByName("Smoothing")
        effect = editorWidget.activeEffect()
        effect.setParameter("SmoothingMethod", "MORPHOLOGICAL_CLOSING")
        #effect.setParameter("KernelSizeMm", "0.4")
        effect.setParameter("KernelSizeMm", str(self.ui.ClosingSmooth_selector.value))
        effect.self().onApply()
        slicer.app.processEvents()

        editorWidget.setActiveEffectByName("Smoothing")
        effect = editorWidget.activeEffect()
        effect.setParameter("SmoothingMethod", "GAUSSIAN")
        #effect.setParameter("GaussianStandardDeviationMm", "0.2")
        effect.setParameter("GaussianStandardDeviationMm", str(self.ui.Gaussian_selector.value))
        effect.self().onApply()
        slicer.app.processEvents()



    def RingsAndBooleans(self):   


        def prepareModel(modelNode):
            """Triangulate, clean, normals """

            tri = vtk.vtkTriangleFilter()
            tri.SetInputData(modelNode.GetPolyData())
            tri.Update()

            clean = vtk.vtkCleanPolyData()
            clean.SetInputData(tri.GetOutput())
            clean.Update()

            normals = vtk.vtkPolyDataNormals()
            normals.SetInputData(clean.GetOutput())
            normals.ConsistencyOn()
            normals.AutoOrientNormalsOn()
            normals.SplittingOff()
            normals.Update()

            modelNode.SetAndObservePolyData(normals.GetOutput())
            return modelNode


        def obbToModel(modelNode, name="OBB_Model", paddingZ=10, shrink=0.98):

            slicer.vtkSlicerTransformLogic().hardenTransform(modelNode)

            polyData = modelNode.GetPolyData()

            obbTree = vtk.vtkOBBTree()
            obbTree.SetDataSet(polyData)
            obbTree.BuildLocator()

            corner = [0,0,0]
            maxAxis = [0,0,0]
            midAxis = [0,0,0]
            minAxis = [0,0,0]
            size = [0,0,0]

            obbTree.ComputeOBB(polyData, corner, maxAxis, midAxis, minAxis, size)

            lx = vtk.vtkMath.Norm(maxAxis) * shrink
            ly = vtk.vtkMath.Norm(midAxis) * shrink
            lz = vtk.vtkMath.Norm(minAxis) + paddingZ

            xAxis = [i / vtk.vtkMath.Norm(maxAxis) for i in maxAxis]
            yAxis = [i / vtk.vtkMath.Norm(midAxis) for i in midAxis]
            zAxis = [i / vtk.vtkMath.Norm(minAxis) for i in minAxis]

            cube = vtk.vtkCubeSource()
            cube.SetXLength(lx)
            cube.SetYLength(ly)
            cube.SetZLength(lz)
            cube.Update()

            matrix = vtk.vtkMatrix4x4()
            for i in range(3):
                matrix.SetElement(i, 0, xAxis[i])
                matrix.SetElement(i, 1, yAxis[i])
                matrix.SetElement(i, 2, zAxis[i])

            center = [
                corner[0] + 0.5*(maxAxis[0]+midAxis[0]+minAxis[0]),
                corner[1] + 0.5*(maxAxis[1]+midAxis[1]+minAxis[1]),
                corner[2] + 0.5*(maxAxis[2]+midAxis[2]+minAxis[2])
            ]

            for i in range(3):
                matrix.SetElement(i, 3, center[i])

            transform = vtk.vtkTransform()
            transform.SetMatrix(matrix)

            tf = vtk.vtkTransformPolyDataFilter()
            tf.SetInputConnection(cube.GetOutputPort())
            tf.SetTransform(transform)
            tf.Update()

            outNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode", name)
            outNode.SetAndObservePolyData(tf.GetOutput())

            return outNode


        selectedRings = self.ui.ringSelector.checkedNodes()
        ringNodes = list(selectedRings)
     
        
        if not ringNodes:
            print("[ERROR] No rings selected")
            return
        def extractImplantID(name):
            return name.split(":")[0]

        obbModels = []

        for ringNode in ringNodes:

            prepareModel(ringNode)

            implantID = extractImplantID(ringNode.GetName())

            obbModel = obbToModel(
                ringNode,
                name=f"{implantID}_OBB",
                paddingZ=50,
                shrink=0.98
            )

            obbModels.append(obbModel)

            obbModel.SetDisplayVisibility(False)
            ringNode.GetDisplayNode().SetVisibility(False)


        def getModelNodesByKeyword(keyword):
            nodes = slicer.util.getNodesByClass("vtkMRMLModelNode")
            #return [n for n in nodes if keyword.lower() in n.GetName().lower()]
            return [n for n in nodes if keyword.lower() in n.GetName().lower() and n.GetPolyData()]



        def importModelsToSegmentation(segmentationNode, modelNodes):

            segmentationLogic = slicer.modules.segmentations.logic()
            importedSegmentIDs = []

            for model in modelNodes:

                beforeIDs = set([
                    segmentationNode.GetSegmentation().GetNthSegmentID(i)
                    for i in range(segmentationNode.GetSegmentation().GetNumberOfSegments())
                ])

                segmentationLogic.ImportModelToSegmentationNode(model, segmentationNode)

                afterIDs = set([
                    segmentationNode.GetSegmentation().GetNthSegmentID(i)
                    for i in range(segmentationNode.GetSegmentation().GetNumberOfSegments())
                ])

                newIDs = list(afterIDs - beforeIDs)

                if len(newIDs) == 1:
                    segID = newIDs[0]

                    # 🔥 τώρα είναι safe να βάλεις name
                    segmentationNode.GetSegmentation().GetSegment(segID).SetName(model.GetName())

                    importedSegmentIDs.append(segID)
                    print(f"[OK] Imported: {model.GetName()} → {segID}")

                else:
                    print(f"[ERROR] Could not detect new segment for {model.GetName()}")

            return importedSegmentIDs


        def applyLogicalOperation(editorWidget, segmentationNode, targetSegmentName, modifierSegmentIDs, operation):

            targetID = segmentationNode.GetSegmentation().GetSegmentIdBySegmentName(targetSegmentName)

            editorWidget.setCurrentSegmentID(targetID)
            editorWidget.setActiveEffectByName("Logical operators")
            effect = editorWidget.activeEffect()

            for modID in modifierSegmentIDs:

                effect.setParameter("Operation", operation)
                effect.setParameter("ModifierSegmentID", modID)
                effect.self().onApply()

                modName = segmentationNode.GetSegmentation().GetSegment(modID).GetName()
                print(f"[INFO] {operation} applied with {modName}")

        def isSegmentValid(segmentationNode, segmentID):
            seg = segmentationNode.GetSegmentation().GetSegment(segmentID)
            return seg is not None
        

        def reinforceRingsWithShell(editorWidget, segmentationNode, guideshellName, ringSegmentIDs, marginSize=1.0):

            # 🔥 Ensure valid labelmaps
            segmentationNode.CreateBinaryLabelmapRepresentation()
           

            seg = segmentationNode.GetSegmentation()

            guideshellID = seg.GetSegmentIdBySegmentName(guideshellName)

           
            seg.AddEmptySegment("Rings_Merged")
            mergedID = seg.GetSegmentIdBySegmentName("Rings_Merged")

            editorWidget.setCurrentSegmentID(mergedID)
            if not isSegmentValid(segmentationNode, mergedID):
                print("[ERROR] Invalid merged segment")
                return
            editorWidget.setActiveEffectByName("Logical operators")
            effect = editorWidget.activeEffect()

            for rid in ringSegmentIDs:
                effect.setParameter("Operation", "UNION")
                effect.setParameter("ModifierSegmentID", rid)
                if not rid:
                    print("[ERROR] Invalid segment ID")
                    continue
                effect.self().onApply()

            print("[OK] Rings merged")
           
            segmentationNode.CreateBinaryLabelmapRepresentation()
            

            # 🔹 2. Copy → Expanded
            seg.AddEmptySegment("Rings_Expanded")
            expandedID = seg.GetSegmentIdBySegmentName("Rings_Expanded")

            editorWidget.setCurrentSegmentID(expandedID)
            if not isSegmentValid(segmentationNode, mergedID):
                print("[ERROR] Invalid merged segment")
                return
            editorWidget.setActiveEffectByName("Logical operators")
            effect = editorWidget.activeEffect()

            effect.setParameter("Operation", "COPY")
            effect.setParameter("ModifierSegmentID", mergedID)
            effect.self().onApply()

            
            segmentationNode.CreateBinaryLabelmapRepresentation()


            
            editorWidget.setCurrentSegmentID(expandedID)
            editorWidget.setActiveEffectByName("Margin")
            effect = editorWidget.activeEffect()
            effect.setParameter("MarginSizeMm", str(marginSize))
            effect.self().onApply()

            print(f"[OK] Margin applied ({marginSize}mm)")

           
            seg.AddEmptySegment("Rings_Contact")
            contactID = seg.GetSegmentIdBySegmentName("Rings_Contact")

            editorWidget.setCurrentSegmentID(contactID)
            if not isSegmentValid(segmentationNode, mergedID):
                print("[ERROR] Invalid merged segment")
                return
            editorWidget.setActiveEffectByName("Logical operators")
            
            effect = editorWidget.activeEffect()

           
            effect.setParameter("Operation", "COPY")
            effect.setParameter("ModifierSegmentID", expandedID)

            effect.self().onApply()

             
            effect.setParameter("Operation", "INTERSECT")
            effect.setParameter("ModifierSegmentID", guideshellID)
            effect.self().onApply()

            print("[OK] Contact region extracted")

           
            editorWidget.setCurrentSegmentID(guideshellID)
            if not isSegmentValid(segmentationNode, mergedID):
                print("[ERROR] Invalid merged segment")
                return
            editorWidget.setActiveEffectByName("Logical operators")
            effect = editorWidget.activeEffect()

            effect.setParameter("Operation", "UNION")
            effect.setParameter("ModifierSegmentID", contactID)
            effect.self().onApply()

            print("[OK] Reinforcement union applied")




        def hideHelperSegments(segmentationNode, segmentIDs):

            displayNode = segmentationNode.GetDisplayNode()

            for sid in segmentIDs:
                displayNode.SetSegmentVisibility(sid, False)

            print("[OK] Helper segments hidden")

        def deleteSegments(segmentationNode, segmentIDs):
            seg = segmentationNode.GetSegmentation()

            for sid in segmentIDs:
                seg.RemoveSegment(sid)

            print("[OK] Helper segments deleted")


        masterVolumeNode = slicer.util.getNode("SubVolume_0.1mm")
        segmentationNode = slicer.util.getNode("Surgical_Guide_Design")

        editorWidget = slicer.modules.segmenteditor.widgetRepresentation().self().editor
        editorWidget.setSegmentationNode(segmentationNode)
        editorWidget.setSourceVolumeNode(masterVolumeNode)


        segmentationNode=slicer.util.getNode('Surgical_Guide_Design')

        hasRings = len(ringNodes) > 0

        if hasRings:            

            obbSegmentIDs = importModelsToSegmentation(segmentationNode, obbModels)
            ringSegmentIDs = importModelsToSegmentation(segmentationNode, ringNodes)

 

            
            applyLogicalOperation(editorWidget, segmentationNode, "guideshell", obbSegmentIDs, "SUBTRACT")

           
            reinforceRingsWithShell(
                editorWidget,
                segmentationNode,
                "guideshell",
                ringSegmentIDs,
                marginSize=0.5
            )

         
            applyLogicalOperation(editorWidget, segmentationNode, "guideshell", ringSegmentIDs, "UNION")
            
        else:
            print("[INFO] Guide will be solid (no rings)")
             


      
        hideHelperSegments(segmentationNode, ringSegmentIDs)


        deleteSegments(segmentationNode, obbSegmentIDs)

        


    def onsubtractbase(self):    
        print("[INFO] Ξεκινά η τελική προσαρμογή (Fitting): Guideshell MINUS Base")

      
        try:
            masterVolumeNode = slicer.util.getNode("SubVolume_0.1mm")
            segmentationNode = slicer.util.getNode("Surgical_Guide_Design")
        except:
            print("❌ Σφάλμα: Δεν βρέθηκαν τα nodes.")
            return

        
        editorWidget = slicer.modules.segmenteditor.widgetRepresentation().self().editor
        editorWidget.setSegmentationNode(segmentationNode)
        editorWidget.setSourceVolumeNode(masterVolumeNode)

       
        baseNodeName = self.ui.baseSelector.currentNode().GetName()
        baseSegmentID = segmentationNode.GetSegmentation().GetSegmentIdBySegmentName(baseNodeName)
        guideshellID = segmentationNode.GetSegmentation().GetSegmentIdBySegmentName("guideshell")

        
        if not baseSegmentID or not guideshellID:
            print(f"❌ Fitting failed: Guideshell({guideshellID}) ή Base({baseSegmentID}) λείπει.")
            return

        
        
        marginSize = str(self.ui.offset_selector.value) 
        
        print(f"[INFO] Εφαρμογή Margin {marginSize}mm στη βάση...")
        editorWidget.setCurrentSegmentID(baseSegmentID)
        editorWidget.setActiveEffectByName("Margin")
        marginEffect = editorWidget.activeEffect()
        marginEffect.setParameter("MarginSizeMm", marginSize)
        marginEffect.self().onApply()

        
        print("[INFO] Εκτέλεση Subtraction...")
        editorWidget.setCurrentSegmentID(guideshellID)
        editorWidget.setActiveEffectByName("Logical operators")
        logicEffect = editorWidget.activeEffect()
        
        logicEffect.setParameter("Operation", "SUBTRACT")
        logicEffect.setParameter("ModifierSegmentID", baseSegmentID)
        
        slicer.app.processEvents() 
        logicEffect.self().onApply()


        slicer.util.selectModule("SegmentEditor")
        
        segmentationNode = slicer.util.getNode('Surgical_Guide_Design')
        
        segmentEditorWidget = slicer.modules.segmenteditor.widgetRepresentation().self().editor
        segmentEditorWidget.setSegmentationNode(segmentationNode)        
        segmentationNode.CreateClosedSurfaceRepresentation()        
        segmentationNode.GetDisplayNode().SetVisibility(True)

        self.ui.curveSelector.currentNode().GetDisplayNode().SetVisibility(False)

        self.ui.baseSelector.currentNode().GetDisplayNode().SetVisibility(False)
        
        
        print(f"✅ Επιτυχία! Ο οδηγός προσαρμόστηκε στη βάση {baseNodeName} με offset {marginSize}mm.")

    def runGuidePipeline(self):

        try:
            # Step 1
            #self.progress.setLabelText("Βήμα 1/3: Curve and Clip...")
            # Step 1: Έλεγχος επιστροφής
            if not self.CurveAndClip():
                # Αν επιστρέψει False, σταματάμε εδώ. 
                # Το errorDisplay το δείξαμε ήδη μέσα στην CurveAndClip.
                return       

            # Step 2
            #self.progress.setLabelText("Βήμα 2/3: Volume and Editor...")
            self.VolumeAndEditor()

            # Step 3
            #self.progress.setLabelText("Βήμα 3/3: Rings and Booleans...")
            self.RingsAndBooleans()

            self.onsubtractbase()

            self.progress.setLabelText("Ολοκληρώθηκε!")

        finally:
            
            self.timer.stop()
            self.progress.close()

            
    def onCreateGuide(self):

        # 1. Create realtime progress dialog (infinite mode)
        self.progress = qt.QProgressDialog("Step 1/3: Curve, Clip and Shell...\n Step 2/3: Upsampling Volume and Segmentation Geometry... \n Step 3/3: Editor Effects and Booleans Operations...\n Please wait a minute... Thank you for your patience!", "Cancel", 0, 0)
        self.progress.setWindowTitle("Processing...")
        self.progress.setWindowModality(qt.Qt.WindowModal)
        self.progress.setMinimumDuration(0)
        self.progress.show()


        # 2. Start animation timer (UI stays alive)
        self.timer = qt.QTimer()
        self.timer.setInterval(50)  # 20 FPS animation
        self.timer.timeout.connect(lambda: slicer.app.processEvents())
        self.timer.start()

        # 3. Run the heavy pipeline in background
        qt.QTimer.singleShot(0, self.runGuidePipeline)



    def cleanupScene(self):

        
        temp_keywords = ["_OBB", "Crop_ROI", "SubVolume_0.1mm", "guideshell","guideshellbase", "CropVolumeParameters", "DynamicModeler"]

        
        allNodes = slicer.util.getNodesByClass("vtkMRMLNode")
        nodesToRemove = []

        for node in allNodes:
            nodeName = node.GetName() # Παίρνουμε το όνομα από το ίδιο το node
            for kw in temp_keywords:
                if kw in nodeName:
                    nodesToRemove.append(node)
                    break

        
        designNode = slicer.mrmlScene.GetFirstNodeByName("Surgical_Guide_Design")
        if designNode:
            nodesToRemove.append(designNode)

        
        for node in set(nodesToRemove):
            
            slicer.mrmlScene.RemoveNode(node)
            
        print(f"✅ Η σκηνή καθαρίστηκε. Διαγράφηκαν {len(set(nodesToRemove))} nodes.")
                    
                    

    def cleanup(self) -> None:
        """Called when the application closes and the module widget is destroyed."""
        self.removeObservers()

    def enter(self) -> None:
        """Called each time the user opens this module."""
        # Make sure parameter node exists and observed
        self.initializeParameterNode()

    def exit(self) -> None:
        """Called each time the user opens a different module."""
        # Do not react to parameter node changes (GUI will be updated when the user enters into the module)
        if self._parameterNode:
            self._parameterNode.disconnectGui(self._parameterNodeGuiTag)
            self._parameterNodeGuiTag = None
            
    def onSceneStartClose(self, caller, event) -> None:
        """Called just before the scene is closed."""
        # Parameter node will be reset, do not use it anymore
        self.setParameterNode(None)

    def onSceneEndClose(self, caller, event) -> None:
        """Called just after the scene is closed."""
        # If this module is shown while the scene is closed then recreate a new parameter node immediately
        if self.parent.isEntered:
            self.initializeParameterNode()

    def initializeParameterNode(self) -> None:
        """Ensure parameter node exists and observed."""
        # Parameter node stores all user choices in parameter values, node selections, etc.
        # so that when the scene is saved and reloaded, these settings are restored.

        self.setParameterNode(self.logic.getParameterNode())


    
    def setParameterNode(self, inputParameterNode: Optional[SurgicalGuideParameterNode]) -> None:
        if self._parameterNode:
            try:
                self._parameterNode.disconnectGui(self._parameterNodeGuiTag)
            except Exception:
                pass
            self._parameterNodeGuiTag = None

        self._parameterNode = inputParameterNode

        if self._parameterNode:
            guiWrapper = SurgicalGuideGui(self.ui)
            self._parameterNodeGuiTag = self._parameterNode.connectGui(guiWrapper)


    
#
# SurgicalGuideLogic
#


class SurgicalGuideLogic(ScriptedLoadableModuleLogic):
    """This class should implement all the actual
    computation done by your module.  The interface
    should be such that other python code can import
    this class and make use of the functionality without
    requiring an instance of the Widget.
    Uses ScriptedLoadableModuleLogic base class, available at:
    https://github.com/Slicer/Slicer/blob/main/Base/Python/slicer/ScriptedLoadableModule.py
    """

    def __init__(self) -> None:
        """Called when the logic class is instantiated. Can be used for initializing member variables."""
        ScriptedLoadableModuleLogic.__init__(self)

    def getParameterNode(self):
        return SurgicalGuideParameterNode(super().getParameterNode())


# SurgicalGuideTest
#


class SurgicalGuideTest(ScriptedLoadableModuleTest):
   pass
