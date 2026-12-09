<?php
declare(strict_types=1);
/** Returns owner/member permission for a project, or null when inaccessible. */
function project_access(mysqli $db, int $projectId, int $userId): ?array {
    $q=$db->prepare('SELECT p.id,p.user_id,p.name,p.description,p.status,\'owner\' AS access_role FROM projects p WHERE p.id=? AND p.user_id=?');
    $q->bind_param('ii',$projectId,$userId); $q->execute(); $row=$q->get_result()->fetch_assoc();
    if ($row) return $row;
    $q=$db->prepare('SELECT p.id,p.user_id,p.name,p.description,p.status,pm.role AS access_role FROM projects p JOIN project_members pm ON pm.project_id=p.id WHERE p.id=? AND pm.user_id=?');
    $q->bind_param('ii',$projectId,$userId); $q->execute(); return $q->get_result()->fetch_assoc() ?: null;
}
function project_can_edit(?array $access): bool { return $access && in_array($access['access_role'],['owner','editor'],true); }
