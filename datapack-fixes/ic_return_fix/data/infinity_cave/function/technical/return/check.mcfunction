tag @s add ic.check
data remove storage temp data.check

$data modify storage temp data.check set from storage temp data."$(UUID)"

execute if data storage temp data.check.slotoff if data storage temp data.check.slotoff.components run function infinity_cave:technical/return/set_item_off with storage temp data.check.slotoff
execute if data storage temp data.check.slotoff unless data storage temp data.check.slotoff.components run function infinity_cave:technical/return/set_item_off_plain with storage temp data.check.slotoff
execute if data storage temp data.check.slot0 if data storage temp data.check.slot0.components run function infinity_cave:technical/return/set_item with storage temp data.check.slot0
execute if data storage temp data.check.slot0 unless data storage temp data.check.slot0.components run function infinity_cave:technical/return/set_item_plain with storage temp data.check.slot0
execute if data storage temp data.check.slot1 if data storage temp data.check.slot1.components run function infinity_cave:technical/return/set_item with storage temp data.check.slot1
execute if data storage temp data.check.slot1 unless data storage temp data.check.slot1.components run function infinity_cave:technical/return/set_item_plain with storage temp data.check.slot1
execute if data storage temp data.check.slot2 if data storage temp data.check.slot2.components run function infinity_cave:technical/return/set_item with storage temp data.check.slot2
execute if data storage temp data.check.slot2 unless data storage temp data.check.slot2.components run function infinity_cave:technical/return/set_item_plain with storage temp data.check.slot2
execute if data storage temp data.check.slot3 if data storage temp data.check.slot3.components run function infinity_cave:technical/return/set_item with storage temp data.check.slot3
execute if data storage temp data.check.slot3 unless data storage temp data.check.slot3.components run function infinity_cave:technical/return/set_item_plain with storage temp data.check.slot3
execute if data storage temp data.check.slot4 if data storage temp data.check.slot4.components run function infinity_cave:technical/return/set_item with storage temp data.check.slot4
execute if data storage temp data.check.slot4 unless data storage temp data.check.slot4.components run function infinity_cave:technical/return/set_item_plain with storage temp data.check.slot4
execute if data storage temp data.check.slot5 if data storage temp data.check.slot5.components run function infinity_cave:technical/return/set_item with storage temp data.check.slot5
execute if data storage temp data.check.slot5 unless data storage temp data.check.slot5.components run function infinity_cave:technical/return/set_item_plain with storage temp data.check.slot5
execute if data storage temp data.check.slot6 if data storage temp data.check.slot6.components run function infinity_cave:technical/return/set_item with storage temp data.check.slot6
execute if data storage temp data.check.slot6 unless data storage temp data.check.slot6.components run function infinity_cave:technical/return/set_item_plain with storage temp data.check.slot6
execute if data storage temp data.check.slot7 if data storage temp data.check.slot7.components run function infinity_cave:technical/return/set_item with storage temp data.check.slot7
execute if data storage temp data.check.slot7 unless data storage temp data.check.slot7.components run function infinity_cave:technical/return/set_item_plain with storage temp data.check.slot7
execute if data storage temp data.check.slot8 if data storage temp data.check.slot8.components run function infinity_cave:technical/return/set_item with storage temp data.check.slot8
execute if data storage temp data.check.slot8 unless data storage temp data.check.slot8.components run function infinity_cave:technical/return/set_item_plain with storage temp data.check.slot8

data remove storage temp data.check
$data remove storage temp data."$(UUID)"
