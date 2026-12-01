#!/usr/bin/env fish
# verify.fish: drive a freshly built exnode through its safety behaviour and keep the evidence.
#
#   source scripts/verify.fish
#   ex_verify                 # build, run every scenario, write evidence to target/verify/
#   ex_verify --no-build      # use the binary already in target/debug
#
# Each scenario starts scripts/verify_stub.py (a stand-in hub and Ollama on one localhost port),
# runs the real binary against it, and checks the exit status and the lines it must print.  The
# output of every command is kept in target/verify/<scenario>.txt, and target/verify/SUMMARY.txt
# lists each scenario's result, so a PR can show what was run and what it printed.
# Needs cargo, python3 and fish.  Contacts nothing but 127.0.0.1, except the exposed scenario,
# which listens on 0.0.0.0 for a few seconds.

function _exv_stub -a ollama_version bind
    # Start the stub, wait for the port it prints, and leave its pid in $_exv_pid.
    # (Not `version`: fish reserves $version for its own.)
    set -l out (mktemp)
    python3 -I scripts/verify_stub.py --version $ollama_version --bind $bind > $out &
    set -g _exv_pid $last_pid
    for i in (seq 50)
        test -s $out; and break
        sleep 0.1
    end
    head -n1 $out
    rm -f $out
end

function _exv_config -a dir port
    printf '%s\n' \
        "hub_url = \"http://127.0.0.1:$port\"" \
        "key_file = \"$dir/node.key\"" \
        'backend = "ollama"' \
        "backend_url = \"http://127.0.0.1:$port\"" \
        '[[models]]' \
        'name = "qwen3:30b"' \
        'context = 32768' > $dir/node.toml
end

function _exv_expect -a name want_status file
    # Record one scenario: the exit status it had against the one it should have, and the
    # required lines (the remaining arguments, as regexes) present in its output.
    set -l got (cat $file.status)
    set -l missing
    for pattern in $argv[4..-1]
        string match -qr -- $pattern < $file; or set -a missing $pattern
    end
    if test "$got" = "$want_status"; and test (count $missing) -eq 0
        echo "PASS  $name (exit $got)" | tee -a $_exv_dir/SUMMARY.txt
    else
        echo "FAIL  $name (exit $got, wanted $want_status; missing: $missing)" | tee -a $_exv_dir/SUMMARY.txt
        set -g _exv_failed 1
    end
end

function _exv_run -a file
    # Run the rest of the arguments, keeping their output in $file and the status in $file.status.
    begin
        echo "\$ $argv[2..-1]"
        env -u OLLAMA_HOST -u EXNODE_ENROLL_TOKEN $argv[2..-1] 2>&1
        echo $status > $file.status
    end > $file
end

function ex_verify
    argparse 'no-build' -- $argv; or return 1
    set -l bin target/debug/exnode
    if not set -q _flag_no_build
        cargo build --locked -p exnode; or return 1
    end
    set -g _exv_dir target/verify
    rm -rf $_exv_dir; mkdir -p $_exv_dir
    set -g _exv_failed 0
    set -l work (mktemp -d)

    # 1. A new key is created mode 0600 and prints a node id.
    _exv_run $_exv_dir/init-key.txt $bin init --key-out $work/node.key
    stat -c '%a' $work/node.key >> $_exv_dir/init-key.txt
    _exv_expect "init creates a private key" 0 $_exv_dir/init-key.txt '^node_id: ' '^600$'

    # 2. A patched backend on loopback: doctor passes every check.
    set -l port (_exv_stub 0.17.1 127.0.0.1)
    _exv_config $work $port
    _exv_run $_exv_dir/doctor-healthy.txt $bin doctor --config $work/node.toml
    kill $_exv_pid
    _exv_expect "doctor passes a patched loopback backend" 0 $_exv_dir/doctor-healthy.txt \
        'hub .*answers /health' 'mode 0600' 'backend .*answers' 'result: ok'

    # 3. A vulnerable Ollama: doctor reports REFUSE, and `run` exits 78 before contacting the hub.
    set port (_exv_stub 0.17.0 127.0.0.1)
    _exv_config $work $port
    _exv_run $_exv_dir/doctor-vulnerable.txt $bin doctor --config $work/node.toml
    _exv_run $_exv_dir/run-vulnerable.txt timeout 30 $bin run --config $work/node.toml
    kill $_exv_pid
    _exv_expect "doctor refuses a vulnerable backend" 1 $_exv_dir/doctor-vulnerable.txt 'REFUSE.*backend version'
    _exv_expect "run exits 78 on a vulnerable backend" 78 $_exv_dir/run-vulnerable.txt 'refusing to serve'

    # 4. A backend listening beyond loopback: doctor refuses it as exposed.
    set port (_exv_stub 0.17.1 0.0.0.0)
    _exv_config $work $port
    _exv_run $_exv_dir/doctor-exposed.txt $bin doctor --config $work/node.toml
    kill $_exv_pid
    _exv_expect "doctor refuses an exposed backend" 1 $_exv_dir/doctor-exposed.txt 'REFUSE'

    # 5. A key file others can read: doctor fails it.
    chmod 0644 $work/node.key
    set port (_exv_stub 0.17.1 127.0.0.1)
    _exv_config $work $port
    _exv_run $_exv_dir/doctor-key-mode.txt $bin doctor --config $work/node.toml
    kill $_exv_pid
    _exv_expect "doctor fails a key file others can read" 1 $_exv_dir/doctor-key-mode.txt 'FAIL.*key file'

    rm -rf $work
    echo "evidence: $_exv_dir"
    return $_exv_failed
end
