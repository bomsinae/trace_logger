#!/usr/bin/env python3
import argparse
import datetime as dt
import os
import shlex
import shutil
import signal
import subprocess
import sys
import time


stop_requested = False


def on_stop_signal(_signum, _frame):
    global stop_requested
    stop_requested = True


def parse_args():
    parser = argparse.ArgumentParser(
        description="지정한 IP(또는 호스트)로 주기적으로 traceroute를 실행하고 로그 파일에 누적 저장합니다."
    )
    parser.add_argument("target", help="대상 IP 또는 호스트명")
    parser.add_argument(
        "-i",
        "--interval",
        type=float,
        default=60.0,
        help="실행 주기(초), 기본값: 60",
    )
    parser.add_argument(
        "-o",
        "--output",
        default=None,
        help="로그 파일 경로 (미지정 시 trace_<target>_<timestamp>.log)",
    )
    parser.add_argument(
        "-m",
        "--max-hops",
        type=int,
        default=30,
        help="최대 hop 수, 기본값: 30",
    )
    parser.add_argument(
        "-w",
        "--wait-seconds",
        type=float,
        default=2.0,
        help="각 probe 응답 대기 시간(초), 기본값: 2.0",
    )
    parser.add_argument(
        "-q",
        "--queries",
        type=int,
        default=3,
        help="hop당 probe 개수, 기본값: 3",
    )
    parser.add_argument(
        "--protocol",
        choices=("icmp", "udp", "tcp"),
        default="udp",
        help="traceroute 프로토콜, 기본값: udp",
    )
    parser.add_argument(
        "--resolve-hostnames",
        action="store_true",
        help="IP 대신 DNS 역조회 결과 표시 (기본값: 비활성화, -n 사용)",
    )
    parser.add_argument(
        "--count",
        type=int,
        default=0,
        help="실행 횟수 제한 (0이면 무한 반복)",
    )
    parser.add_argument(
        "--command",
        default="traceroute",
        help="사용할 traceroute 명령어 이름/경로, 기본값: traceroute",
    )
    return parser.parse_args()


def validate_args(args):
    if args.interval <= 0:
        raise ValueError("--interval 은 0보다 커야 합니다.")
    if args.max_hops <= 0:
        raise ValueError("--max-hops 는 0보다 커야 합니다.")
    if args.wait_seconds <= 0:
        raise ValueError("--wait-seconds 는 0보다 커야 합니다.")
    if args.queries <= 0:
        raise ValueError("--queries 는 0보다 커야 합니다.")
    if args.count < 0:
        raise ValueError("--count 는 0 이상이어야 합니다.")


def resolve_command(command):
    if os.path.isabs(command) or os.path.sep in command:
        if os.path.exists(command):
            return command
        return None
    return shutil.which(command)


def make_output_path(target, provided):
    if provided:
        return provided
    safe_target = "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in target)
    ts = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"trace_{safe_target}_{ts}.log"


def build_traceroute_command(args, command_path):
    cmd = [command_path]
    if args.protocol == "icmp":
        cmd.append("-I")
    elif args.protocol == "tcp":
        cmd.append("-T")
    if not args.resolve_hostnames:
        cmd.append("-n")
    cmd.extend(
        [
            "-m",
            str(args.max_hops),
            "-w",
            str(args.wait_seconds),
            "-q",
            str(args.queries),
            args.target,
        ]
    )
    return cmd


def sleep_until_next(interval):
    # 짧게 끊어 자면서 중간 중단 신호를 빠르게 반영한다.
    remain = interval
    while remain > 0 and not stop_requested:
        step = min(0.2, remain)
        time.sleep(step)
        remain -= step


def main():
    signal.signal(signal.SIGINT, on_stop_signal)
    signal.signal(signal.SIGTERM, on_stop_signal)

    try:
        args = parse_args()
        validate_args(args)
    except ValueError as exc:
        print(f"입력값 오류: {exc}", file=sys.stderr)
        return 2

    command_path = resolve_command(args.command)
    if not command_path:
        print(
            f"명령어를 찾을 수 없습니다: {args.command}\n"
            "traceroute 패키지가 설치되어 있는지 확인하세요.",
            file=sys.stderr,
        )
        return 127

    output_path = make_output_path(args.target, args.output)
    output_dir = os.path.dirname(os.path.abspath(output_path))
    os.makedirs(output_dir, exist_ok=True)

    run_count = 0
    started_at = dt.datetime.now().isoformat(timespec="seconds")
    trace_cmd = build_traceroute_command(args, command_path)

    with open(output_path, "a", encoding="utf-8", buffering=1) as log:
        log.write("=== Trace Logger Start ===\n")
        log.write(f"Started At: {started_at}\n")
        log.write(f"Target: {args.target}\n")
        log.write(f"Protocol: {args.protocol}\n")
        log.write(f"Interval Seconds: {args.interval}\n")
        log.write(f"Command: {shlex.join(trace_cmd)}\n")
        if args.count > 0:
            log.write(f"Max Count: {args.count}\n")
        else:
            log.write("Max Count: unlimited\n")
        log.write("\n")

        while not stop_requested:
            run_count += 1
            step_started = dt.datetime.now()
            result = subprocess.run(
                trace_cmd,
                capture_output=True,
                text=True,
                check=False,
            )
            step_ended = dt.datetime.now()

            log.write(f"=== Trace #{run_count} ===\n")
            log.write(f"Started: {step_started.isoformat(timespec='seconds')}\n")
            log.write(f"Finished: {step_ended.isoformat(timespec='seconds')}\n")
            log.write(f"Elapsed Seconds: {(step_ended - step_started).total_seconds():.3f}\n")
            log.write(f"Return Code: {result.returncode}\n")
            log.write("--- STDOUT ---\n")
            log.write(result.stdout or "(empty)\n")
            if result.stdout and not result.stdout.endswith("\n"):
                log.write("\n")
            log.write("--- STDERR ---\n")
            log.write(result.stderr or "(empty)\n")
            if result.stderr and not result.stderr.endswith("\n"):
                log.write("\n")
            log.write("\n")

            if args.count > 0 and run_count >= args.count:
                break
            if stop_requested:
                break
            sleep_until_next(args.interval)

        log.write("=== Trace Logger Stop ===\n")
        log.write(f"Stopped At: {dt.datetime.now().isoformat(timespec='seconds')}\n\n")

    print(f"완료: 실행 횟수={run_count}, 로그 파일={os.path.abspath(output_path)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
