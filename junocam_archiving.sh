#!/bin/zsh

archive ()
{
	mkdir /Volumes/SamsungT9/scratch/JNC_bundle/orbit${PERIJOVE}
	
	cd ~/Dropbox/Io/Juno/PJ${PERIJOVE}/JunoCam/
	observations=(JNCE_*)
	
	for observation in "${observations[@]}"
	do
		destination_directory=/Volumes/SamsungT9/scratch/JNC_bundle/orbit${PERIJOVE}/${observation}
		source_directory=/Users/perry/Dropbox/Io/Juno/PJ${PERIJOVE}/JunoCam/${observation}
		mkdir ${destination_directory}
		cd ${source_directory}
		
		cp -r controlled ${destination_directory}
		
		cp ${observation}.map ${destination_directory}
		cp ${observation}.photom.cub ${destination_directory}
		cp ${observation}.photomsimp.cub ${destination_directory}
		cp ${observation}.photomsimp.tfw ${destination_directory}
		cp ${observation}.photomsimp.tif ${destination_directory}
		cp ${observation}.point.cub ${destination_directory}
		cp ${observation}.point.pgw ${destination_directory}
		cp ${observation}.point.png ${destination_directory}
		cp ${observation}.point.tfw ${destination_directory}
		cp ${observation}.point.tif ${destination_directory}
		cp ${observation}.simp.cub ${destination_directory}
		cp ${observation}.simp.pgw ${destination_directory}
		cp ${observation}.simp.png ${destination_directory}
		
		cp ${observation}.photrim.cub ${destination_directory}
		cp ${observation}.photrim.pgw ${destination_directory}
		cp ${observation}.photrim.png ${destination_directory}
		cp ${observation}.photrimsimp.cub ${destination_directory}
		cp ${observation}.photrimsimp.tfw ${destination_directory}
		cp ${observation}.photrimsimp.tif ${destination_directory}
	done
	
	destination_directory=/Volumes/SamsungT9/scratch/JNC_bundle/orbit${PERIJOVE}/map
	source_directory=/Users/perry/Dropbox/Io/Juno/PJ${PERIJOVE}/JunoCam/map
	
	mkdir ${destination_directory}
	
	cd ${source_directory}
	
	cp JNC_PJ${PERIJOVE}.simp.cub ${destination_directory}
	cp JNC_PJ${PERIJOVE}.simp.pgw ${destination_directory}
	cp JNC_PJ${PERIJOVE}.simp.png ${destination_directory}
	cp JNC_PJ${PERIJOVE}.simp.tfw ${destination_directory}
	cp JNC_PJ${PERIJOVE}.simp.tif ${destination_directory}

}

PERIJOVE=55
archive
PERIJOVE=57
archive
PERIJOVE=58
archive
PERIJOVE=60
archive
