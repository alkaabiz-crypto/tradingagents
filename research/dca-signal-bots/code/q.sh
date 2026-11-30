# resumable queue: each line of queue.txt runs once; done lines are recorded in queue.done
cd /home/user/dca; touch queue.done
while IFS= read -r line; do
  [ -z "$line" ] && continue
  grep -qxF "$line" queue.done && continue
  echo "== $line"; sh -c "$line" && echo "$line" >> queue.done
done < queue.txt
echo QDONE
